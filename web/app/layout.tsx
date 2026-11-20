import './globals.css';
import type { Metadata } from 'next';
export const metadata:Metadata={title:'NDTP | Claim Monitoring',description:'Cluster and anomaly monitoring dashboard'};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}
