import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sortedHistory,growth,csv} from '../lib/analytics.mjs';
test('DEMO: calculs mensuels sur dates calendaires, sans combler une lacune',()=>{
 const rows=sortedHistory([{month:'2025-02-01',value:110},{month:'2024-02-01',value:100}]);
 assert.equal(growth(rows,1),null);
 assert.ok(Math.abs(growth(rows,12)-10)<1e-10);
 assert.equal(rows[0].month,'2024-02-01');
});
test('DEMO: indice nul et série vide',()=>{assert.equal(growth([],1),null);assert.equal(growth([{month:'2025-01-01',value:0},{month:'2025-02-01',value:2}],1),null);});
test('DEMO: export CSV sans formule active',()=>{assert.ok(csv([{secteur:'=X',valeur:1}]).includes('"\'=X"'));});
