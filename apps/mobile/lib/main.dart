import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:fl_chart/fl_chart.dart';
import 'package:dio/dio.dart';
import 'api.dart';

void main() => runApp(const ProviderScope(child: CostPredict()));

class CostPredict extends StatelessWidget {
  const CostPredict({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'CostPredict AI',
    theme: ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xff00765b)),
      useMaterial3: true,
    ),
    home: const Portal(),
  );
}

String message(Object e) {
  if (e is FormatException) return e.message;
  if (e is DioException) {
    final body = e.response?.data;
    if (body is Map && body['detail'] is String) return body['detail'];
  }
  return 'Connexion indisponible ou saisie invalide.';
}

class Portal extends ConsumerStatefulWidget {
  const Portal({super.key});
  @override
  ConsumerState<Portal> createState() => _PortalState();
}

class _PortalState extends ConsumerState<Portal> {
  String page = 'Chargement', sector = '', feedback = '';
  int horizon = 1;
  bool busy = false;
  Future<Snapshot>? pending;
  final email = TextEditingController(), password = TextEditingController();
  final organization = TextEditingController();
  final alertThreshold = TextEditingController();
  final fields = List.generate(4, (_) => TextEditingController());
  final notices = FlutterLocalNotificationsPlugin();
  Api get api => ref.read(apiProvider);
  @override
  void initState() {
    super.initState();
    restore();
  }

  Future<void> restore() async {
    try {
      final token = await api.store.read(key: 'access');
      if (mounted) open(token == null ? 'Bienvenue' : 'Accueil');
    } catch (error) {
      if (!mounted) return;
      open('Connexion');
      setState(() => feedback = message(error));
    }
  }

  @override
  void dispose() {
    for (final c in [
      email,
      password,
      organization,
      alertThreshold,
      ...fields,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  void open(String name) {
    if (!mounted) return;
    final paths = {
      'Accueil': '/sectors',
      'Secteurs': '/sectors',
      'Historique':
          '/indices/history?sector=${Uri.encodeQueryComponent(sector)}',
      'Veille': '/watchlist',
      'Alertes': '/alerts',
      'Profil': '/auth/me',
      'Prévisions': '/forecasts/history',
    };
    setState(() {
      page = name;
      feedback = '';
      pending = paths.containsKey(name) ? load(paths[name]!) : null;
    });
  }

  Future<Snapshot> load(String path) async {
    try {
      return await api.read(path);
    } on SessionExpired {
      await signInAgain();
      rethrow;
    }
  }

  Future<void> signInAgain() async {
    await api.logout();
    if (!mounted) return;
    sector = '';
    open('Connexion');
    setState(() => feedback = 'Session expirée. Connectez-vous de nouveau.');
  }

  Future<void> action(Future<void> Function() fn) async {
    if (busy) return;
    setState(() {
      busy = true;
      feedback = '';
    });
    try {
      await fn();
    } on SessionExpired {
      await signInAgain();
    } catch (e) {
      if (mounted) setState(() => feedback = message(e));
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> notify() async {
    await notices.initialize(
      const InitializationSettings(
        android: AndroidInitializationSettings('@mipmap/ic_launcher'),
      ),
    );
    final granted = await notices
        .resolvePlatformSpecificImplementation<
          AndroidFlutterLocalNotificationsPlugin
        >()
        ?.requestNotificationsPermission();
    if (granted == false) {
      if (mounted) {
        setState(() => feedback = 'Notifications refusées dans Android.');
      }
      return;
    }
    final data = await api.read('/alerts');
    for (final item in (data.value as List).where((v) => v['read'] == false)) {
      await notices.show(
        item['id'],
        'Alerte sectorielle',
        item['message'],
        const NotificationDetails(
          android: AndroidNotificationDetails('prix', 'Prix sectoriels'),
        ),
      );
    }
    if (mounted) {
      setState(() => feedback = 'Alertes synchronisées le ${data.synced}');
    }
  }

  Widget button(String label, Future<void> Function() fn) => FilledButton(
    onPressed: busy ? null : () => action(fn),
    child: Text(label),
  );
  Widget section(Snapshot snap) {
    final value = snap.value;
    final rows = value is List
        ? value
        : value == null
        ? []
        : [value];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          '${snap.offline ? "Hors ligne" : "Synchronisé"} · ${snap.synced.replaceFirst("T", " ").substring(0, 16)} UTC',
        ),
        if (page == 'Historique' && rows.isNotEmpty)
          SizedBox(
            height: 220,
            child: LineChart(
              LineChartData(
                titlesData: const FlTitlesData(show: false),
                lineBarsData: [
                  LineChartBarData(
                    spots: [
                      for (var i = 0; i < rows.length; i++)
                        FlSpot(
                          i.toDouble(),
                          (rows[i]['value'] as num).toDouble(),
                        ),
                    ],
                    dotData: const FlDotData(show: false),
                  ),
                ],
              ),
            ),
          ),
        if (rows.isEmpty)
          const Padding(
            padding: EdgeInsets.all(16),
            child: Text('Aucune donnée disponible.'),
          ),
        for (final r in rows.reversed)
          if (r is String)
            Card(
              child: ListTile(
                title: Text(r),
                trailing: const Icon(Icons.chevron_right),
                onTap: busy
                    ? null
                    : () {
                        sector = r;
                        open('Historique');
                      },
              ),
            )
          else if (r is Map)
            Card(
              child: ListTile(
                title: Text(
                  (r['sector'] ?? r['email'] ?? r['message'] ?? page)
                      .toString(),
                ),
                subtitle: Text(
                  r.entries
                      .where((e) => !['sector', 'email', 'id'].contains(e.key))
                      .map((e) => '${e.key} · ${e.value}')
                      .join('\n'),
                ),
                onTap: busy
                    ? null
                    : page == 'Veille'
                    ? () {
                        sector = r['sector'] as String;
                        open('Historique');
                      }
                    : page == 'Alertes' && r['read'] == false
                    ? () => action(() async {
                        await api.call(
                          '/alerts/${r["id"]}/read',
                          method: 'PATCH',
                        );
                        open('Alertes');
                      })
                    : null,
              ),
            ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final isRegistering = page == 'Inscription';
    final signed = ![
      'Connexion',
      'Inscription',
      'Bienvenue',
      'Chargement',
    ].contains(page);
    return Scaffold(
      appBar: AppBar(
        title: const Text('CostPredict AI'),
        backgroundColor: const Color(0xff10273f),
        foregroundColor: Colors.white,
      ),
      drawer: !signed
          ? null
          : Drawer(
              child: SafeArea(
                child: ListView(
                  children: [
                    for (final name in [
                      'Accueil',
                      'Secteurs',
                      'Prévisions',
                      'Budget',
                      'Veille',
                      'Alertes',
                      'Notifications',
                      'Profil',
                      'Paramètres',
                    ])
                      ListTile(
                        title: Text(name),
                        onTap: busy
                            ? null
                            : () {
                                Navigator.pop(context);
                                open(name);
                              },
                      ),
                  ],
                ),
              ),
            ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(page, style: Theme.of(context).textTheme.headlineMedium),
            const SizedBox(height: 16),
            if (page == 'Chargement' || busy) const LinearProgressIndicator(),
            if (page == 'Bienvenue') ...[
              const Text(
                'Suivez les indices de prix marocains et simulez votre budget achats.',
              ),
              button('Accéder à mon espace', () async => open('Connexion')),
            ],
            if (page == 'Connexion' || isRegistering) ...[
              if (isRegistering)
                TextField(
                  controller: organization,
                  decoration: const InputDecoration(labelText: 'Organisation'),
                ),
              TextField(
                controller: email,
                keyboardType: TextInputType.emailAddress,
                decoration: const InputDecoration(labelText: 'Adresse e-mail'),
              ),
              TextField(
                controller: password,
                obscureText: true,
                decoration: const InputDecoration(labelText: 'Mot de passe'),
              ),
              button(
                isRegistering ? 'Créer mon compte' : 'Se connecter',
                () async {
                  final address = email.text.trim();
                  if (address.isEmpty || password.text.isEmpty) {
                    throw const FormatException(
                      'Renseignez votre adresse et votre mot de passe.',
                    );
                  }
                  if (isRegistering) {
                    if (organization.text.trim().isEmpty ||
                        password.text.trim().length < 10) {
                      throw const FormatException(
                        'Renseignez votre organisation et choisissez un mot de passe d’au moins 10 caractères.',
                      );
                    }
                    await api.register(
                      organization.text.trim(),
                      address,
                      password.text,
                    );
                  } else {
                    await api.login(address, password.text);
                  }
                  password.clear();
                  open('Accueil');
                },
              ),
              TextButton(
                onPressed: busy
                    ? null
                    : () => open(isRegistering ? 'Connexion' : 'Inscription'),
                child: Text(
                  isRegistering ? 'Revenir à la connexion' : 'Créer un compte',
                ),
              ),
            ],
            if (page == 'Historique') ...[
              Text(sector),
              button('Ajouter à la veille', () async {
                await api.call('/watchlist', data: {'sector': sector});
                open('Veille');
              }),
              button('Prévoir cet indice', () async => open('Prévisions')),
              button(
                'Configurer une alerte',
                () async => open('Règle d’alerte'),
              ),
            ],
            if (page == 'Règle d’alerte') ...[
              Text(sector),
              TextField(
                controller: alertThreshold,
                keyboardType: const TextInputType.numberWithOptions(
                  decimal: true,
                ),
                decoration: const InputDecoration(
                  labelText: 'Seuil mensuel (%)',
                ),
              ),
              button('Enregistrer le seuil', () async {
                final threshold = parseNumber(alertThreshold.text);
                if (threshold == null || threshold <= 0 || threshold > 100) {
                  throw const FormatException(
                    'Saisissez un seuil supérieur à 0 et inférieur ou égal à 100 %.',
                  );
                }
                await api.call(
                  '/alerts/rules',
                  data: {'sector': sector, 'threshold': threshold},
                );
                alertThreshold.clear();
                open('Alertes');
                if (mounted) setState(() => feedback = 'Règle enregistrée.');
              }),
            ],
            if (page == 'Prévisions') ...[
              Text(
                sector.isEmpty
                    ? 'Sélectionnez un secteur pour prévoir son indice.'
                    : sector,
              ),
              DropdownButton<int>(
                value: horizon,
                items: [
                  for (final n in [1, 3, 6])
                    DropdownMenuItem(value: n, child: Text('$n mois')),
                ],
                onChanged: busy ? null : (n) => setState(() => horizon = n!),
              ),
              button(
                sector.isEmpty ? 'Choisir un secteur' : 'Calculer',
                () async {
                  if (sector.isEmpty) {
                    open('Secteurs');
                    return;
                  }
                  await api.call(
                    '/forecasts',
                    data: {'sector': sector, 'horizon': horizon},
                  );
                  open('Prévisions');
                },
              ),
            ],
            if (page == 'Budget') ...[
              for (var i = 0; i < 4; i++)
                TextField(
                  controller: fields[i],
                  keyboardType: const TextInputType.numberWithOptions(
                    decimal: true,
                    signed: true,
                  ),
                  decoration: InputDecoration(
                    labelText: [
                      'Budget mensuel (MAD)',
                      'Exposition (%)',
                      'Variation des prix (%)',
                      'Variation des quantités (%)',
                    ][i],
                  ),
                ),
              DropdownButton<int>(
                value: horizon,
                items: [
                  for (final n in [1, 3, 6])
                    DropdownMenuItem(value: n, child: Text('$n mois')),
                ],
                onChanged: busy ? null : (n) => setState(() => horizon = n!),
              ),
              button('Simuler', () async {
                final budget = parseNumber(fields[0].text);
                final exposure = parseNumber(fields[1].text);
                final price = parseNumber(fields[2].text);
                final quantity = fields[3].text.trim().isEmpty
                    ? 0.0
                    : parseNumber(fields[3].text);
                if (budget == null ||
                    budget <= 0 ||
                    budget > 1e13 ||
                    exposure == null ||
                    exposure < 0 ||
                    exposure > 100 ||
                    price == null ||
                    price < -100 ||
                    price > 1000 ||
                    quantity == null ||
                    quantity < -100 ||
                    quantity > 1000) {
                  throw const FormatException(
                    'Saisissez un budget positif, une exposition de 0 à 100 % et des variations de −100 à 1 000 %.',
                  );
                }
                final r = await api.call(
                  '/budget/simulate',
                  data: {
                    'budget': budget,
                    'exposure': exposure,
                    'price_change': price,
                    'quantity_change': quantity,
                    'horizon': horizon,
                  },
                );
                if (mounted) {
                  setState(
                    () => feedback =
                        'Budget simulé · ${r["total"]} MAD\nÉcart · ${r["delta"]} MAD',
                  );
                }
              }),
              const Text(
                'Les indices sectoriels approchent les coûts. Les prix fournisseurs dépendent des contrats.',
              ),
            ],
            if (page == 'Notifications')
              button('Synchroniser les notifications locales', notify),
            if (page == 'Paramètres')
              button('Déconnexion', () async {
                await api.logout();
                sector = '';
                for (final field in fields) {
                  field.clear();
                }
                open('Connexion');
              }),
            if (feedback.isNotEmpty)
              Padding(padding: const EdgeInsets.all(12), child: Text(feedback)),
            if (pending != null)
              FutureBuilder<Snapshot>(
                future: pending,
                builder: (context, s) {
                  if (s.connectionState != ConnectionState.done) {
                    return const LinearProgressIndicator();
                  }
                  if (s.hasError) {
                    return Column(
                      children: [
                        Text(message(s.error!)),
                        button('Réessayer', () async => open(page)),
                      ],
                    );
                  }
                  return section(s.data!);
                },
              ),
          ],
        ),
      ),
    );
  }
}

double? parseNumber(String input) {
  final parsed = double.tryParse(input.trim().replaceAll(',', '.'));
  return parsed != null && parsed.isFinite ? parsed : null;
}
