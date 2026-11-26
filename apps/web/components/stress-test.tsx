'use client';

import {useState, type FormEvent} from 'react';
import {Download, Printer, ShieldCheck} from 'lucide-react';
import {Button} from './ui/button';
import {download, Failure, useAction} from './data';

type Scenario = {key:'lower'|'central'|'upper'; index:number; price_change:number; baseline:number; total:number; delta:number};
type StressResult = {
  assumptions:{sector:string; horizon:number; budget:number; exposure:number; quantity_change:number};
  forecast:{origin:string; origin_value:number; target_month:string; model:string; model_version:string; dataset_version:string};
  scenarios:Scenario[];
  reserve:number;
};

const scenarioNames = {lower:'Borne basse', central:'Prévision centrale', upper:'Borne haute'};
const mad = new Intl.NumberFormat('fr-MA',{style:'currency', currency:'MAD',maximumFractionDigits:2});
const index = new Intl.NumberFormat('fr-MA',{maximumFractionDigits:2});
const percent = new Intl.NumberFormat('fr-MA',{style:'percent', maximumFractionDigits:2,signDisplay:'exceptZero'});
const month = new Intl.DateTimeFormat('fr-MA',{month:'long',year:'numeric',timeZone:'UTC'});
const formatMonth = (value:string) => month.format(new Date(value));

export function StressTest({sectors}:{sectors:string[]}) {
  const action = useAction('budget/stress-test');
  const [result,setResult] = useState<StressResult>();
  const defaultSector = sectors.find(sector => sector.startsWith('Industries Manufacturi')) ?? sectors[0];
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setResult(undefined);
    try {
      const response = await action.mutateAsync({
        sector:fields.get('sector'), horizon:Number(fields.get('horizon')), budget:Number(fields.get('budget')),
        exposure:Number(fields.get('exposure')), quantity_change:Number(fields.get('quantity_change')),
      });
      setResult(response as StressResult);
    } catch {
      // The mutation exposes the server response below the form.
    }
  }
  return <div className="stress-test">
    <section className="card stress-controls">
      <h2>Hypothèses d’achat</h2>
      <p>Chiffrez l’impact de la prévision IPP et de ses deux bornes sur votre budget.</p>
      <form className="operation" onSubmit={submit}>
        <label>Secteur<select name="sector" defaultValue={defaultSector} required>
          {sectors.map(sector=><option key={sector}>{sector}</option>)}
        </select></label>
        <label>Horizon<select name="horizon" defaultValue="6">
          {[1,3,6].map(value=><option key={value} value={value}>{value} mois</option>)}
        </select></label>
        <label>Budget mensuel (MAD)<input name="budget" type="number" defaultValue={100000} min="0.01" max="10000000000000" step="0.01" required/></label>
        <label>Part exposée (%)<input name="exposure" type="number" defaultValue={60} min="0" max="100" step="any" required/></label>
        <label>Variation de volume (%)<input name="quantity_change" type="number" defaultValue={0} min="-100" max="1000" step="any"/></label>
        <Button disabled={action.isPending || !sectors.length}>{action.isPending?'Calcul des scénarios…':'Calculer les scénarios'}</Button>
      </form>
      {action.error && <Failure error={action.error}/>}
    </section>
    {result && <Brief result={result}/>}
  </div>;
}

function Brief({result}:{result:StressResult}) {
  const {assumptions,forecast,scenarios,reserve}=result;
  const central = scenarios.find(s=>s.key==='central')!;
  function exportRows() {
    download(scenarios.map(s=>({
      scenario:scenarioNames[s.key], sector:assumptions.sector, origin:forecast.origin, origin_value:forecast.origin_value,
      target_month:forecast.target_month, index:s.index, price_change_percent:s.price_change,
      monthly_budget_mad:assumptions.budget, exposure_percent:assumptions.exposure,
      quantity_change_percent:assumptions.quantity_change, baseline_mad:s.baseline, total_mad:s.total, delta_mad:s.delta,
      reserve_mad:reserve, model:forecast.model, model_version:forecast.model_version, dataset_version:forecast.dataset_version,
    })), 'costpredict-scenarios-achats');
  }
  return <section className="card stress-report" aria-label="Fiche de décision">
    <div className="sectionHead">
      <div><div className="eyebrow"><ShieldCheck size={17}/> COSTPREDICT AI</div><h2>Fiche de décision achats</h2></div>
      <div className="stress-actions"><Button type="button" variant="secondary" onClick={exportRows}><Download size={16}/> CSV</Button>
      <Button type="button" variant="secondary" onClick={()=>window.print()}><Printer size={16}/> Imprimer</Button></div>
    </div>
    <p>{assumptions.sector} · {month.format(new Date(forecast.origin))} → {formatMonth(forecast.target_month)}</p>
    <dl className="stress-summary">
      <div><dt>Budget de référence</dt><dd>{mad.format(central.baseline)}</dd></div>
      <div><dt>Scénario central</dt><dd>{mad.format(central.total)}</dd></div>
      <div><dt>Réserve haute vs central</dt><dd>{mad.format(reserve)}</dd></div>
    </dl>
    <div className="scroll"><table>
      <caption className="sr-only">Résultats des trois scénarios budgétaires</caption>
      <thead><tr><th>Scénario</th><th>IPP cible</th><th>Variation de prix</th><th>Total</th><th>Écart au budget</th></tr></thead>
      <tbody>{scenarios.map(s=><tr key={s.key} className={s.key==='central'?'scenario-central':undefined}>
        <th scope="row">{scenarioNames[s.key]}</th><td>{index.format(s.index)}</td>
        <td>{percent.format(s.price_change/100)}</td><td>{mad.format(s.total)}</td><td>{mad.format(s.delta)}</td>
      </tr>)}</tbody>
    </table></div>
    <div className="stress-evidence">
      <h3>Hypothèses et provenance</h3>
      <p>IPP observé à l’origine <strong>{index.format(forecast.origin_value)}</strong> · Budget mensuel {mad.format(assumptions.budget)} · Part exposée {index.format(assumptions.exposure)} % · Variation de volume {percent.format(assumptions.quantity_change/100)}</p>
      <p>Modèle <code>{forecast.model}</code> · Version {forecast.model_version}<br/>SHA-256 du jeu utilisé pour l’inférence <code>{forecast.dataset_version}</code></p>
      <small>La variation de l’IPP au mois cible est appliquée uniformément à la part exposée sur l’horizon. Les bornes servent à tester la sensibilité du budget. Les prix fournisseurs dépendent des contrats.</small>
    </div>
  </section>;
}
