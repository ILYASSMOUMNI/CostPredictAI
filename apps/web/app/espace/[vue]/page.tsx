import {notFound} from 'next/navigation';
import {pages} from '@/components/navigation';
import {Workspace} from '@/components/workspace';
export default async function Page({params}:{params:Promise<{vue:string}>}) {
 const {vue}=await params;if(!pages.some(p=>p===vue))notFound();return <Workspace view={vue}/>;
}
