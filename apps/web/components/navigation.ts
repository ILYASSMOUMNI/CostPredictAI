import {LayoutDashboard,Activity,ChartNoAxesCombined,TrendingUp,GitCompareArrows,ShieldAlert,Calculator,Lightbulb,Bookmark,Bell,FileText,Database,Workflow,Layers,ScanLine,Users,Settings,ShieldCheck} from 'lucide-react';
export const sections=[
 {title:'Analyse',items:[['synthese','Vue d’ensemble',LayoutDashboard],['indicateurs','Indicateurs',Activity],['historique','Historique',ChartNoAxesCombined],['previsions','Prévisions IA',TrendingUp],['comparaison','Comparaison sectorielle',GitCompareArrows]]},
 {title:'Décisions achats',items:[['risques','Analyse des risques',ShieldAlert],['budget','Simulation budgétaire',Calculator],['stress-test','Stress test budgétaire',ShieldCheck],['recommandations','Recommandations',Lightbulb],['veille','Liste de veille',Bookmark],['notifications','Notifications',Bell],['rapports','Rapports',FileText]]},
 {title:'Administration',items:[['donnees','Jeux de données',Database],['mlops','Centre MLOps',Workflow],['modeles','Comparaison des modèles',Layers],['derive','Suivi de dérive',ScanLine],['utilisateurs','Utilisateurs',Users],['organisation','Organisation',Settings]]}
] as const;
export const pages=sections.flatMap(s=>[...s.items].map(i=>i[0]));
export function titleOf(slug:string) {for(const s of sections) for(const [id,title] of s.items) if(id===slug) return title;return ''}

