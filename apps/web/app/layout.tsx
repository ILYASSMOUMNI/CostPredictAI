import type {Metadata} from 'next';
import './globals.css';
import {Providers} from '@/components/providers';
export const metadata:Metadata={title:'CostPredict AI · Intelligence achats',description:'Prévision des indices de prix et simulation des budgets industriels au Maroc.'};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="fr"><body><Providers>{children}</Providers></body></html>}
