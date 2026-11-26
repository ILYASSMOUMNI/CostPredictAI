import {test,expect} from '@playwright/test';
import {randomBytes} from 'node:crypto';
import {readFile} from 'node:fs/promises';
test('DEMO · création, historique sectoriel et budget exposé',async ({page})=>{
 const email='browser-'+randomBytes(6).toString('hex')+'@example.test';
 await page.goto('/inscription');
 await page.getByLabel('Organisation',{exact:true}).fill('DEMO · navigateur');
 await page.getByLabel('Adresse e-mail').fill(email);
 await page.getByLabel('Mot de passe').fill(randomBytes(20).toString('hex'));
 await page.getByRole('button',{name:'Créer mon compte'}).click();
 await expect(page.getByRole('heading',{name:'Vue d’ensemble'})).toBeVisible();
 await expect(page.getByRole('img',{name:/Évolution mensuelle/})).toBeVisible();
 await page.getByRole('link',{name:'Simulation budgétaire'}).click();
 await page.getByLabel('Budget mensuel (MAD)').fill('100000');
 await page.getByLabel('Exposition du secteur (%)').fill('50');
 await page.getByLabel('Variation des prix (%)').fill('10');
 await page.getByLabel('Horizon').selectOption('3');
 await page.getByRole('button',{name:'Simuler le budget'}).click();
 await expect(page.getByRole('status')).toContainText(/315[.\s]?000/);
 await page.getByRole('button',{name:'Déconnexion'}).click();
 await expect(page).toHaveURL(/connexion$/);
});

test('DEMO · stress test avec le Champion manufacturier', async ({page}) => {
 const signup = await page.request.post('/api/gateway/auth/register', {data: {
   email:'stress-'+randomBytes(6).toString('hex')+'@example.test',
   password:randomBytes(20).toString('hex'),
   organization:'DEMO · stress test',
 }});
 expect(signup.status()).toBe(201);
 await page.goto('/espace/stress-test');
 await expect(page.getByLabel('Secteur')).toHaveValue(/Industries Manufacturi/);
 await expect(page.getByLabel('Horizon')).toHaveValue('6');
 await page.getByRole('button',{name:'Calculer les scénarios'}).click();
 const brief = page.getByRole('region',{name:'Fiche de décision'});
 await expect(brief).toBeVisible({timeout:45_000});
 await expect(brief.getByRole('row')).toHaveCount(4);
 await expect(brief).toContainText(/Version \d+/);
 await expect(brief).toContainText(/[0-9a-f]{64}/);
 const download = page.waitForEvent('download');
 await brief.getByRole('button',{name:'CSV'}).click();
 const csv = await download;
 expect(csv.suggestedFilename()).toBe('costpredict-scenarios-achats.csv');
 expect(await readFile((await csv.path())!,'utf8')).toContain('Prévision centrale');
 await page.emulateMedia({media:'print'});
 await expect(brief).toBeVisible();
 await expect(page.getByRole('heading',{name:'Hypothèses d’achat'})).toBeHidden();
});
