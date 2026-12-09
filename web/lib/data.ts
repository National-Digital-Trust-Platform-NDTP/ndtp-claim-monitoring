import 'server-only';
import { Client } from 'pg';

export interface SampleClaim { text:string; url:string; source:string }
export interface Cluster { cluster_id:number; representative_text:string; size:number; sources:string[]; total_engagement:number; sample_claims:SampleClaim[]; is_spike:boolean }
export interface Anomaly { cluster_id:number; representative_text:string; bucket_start:string; bucket_count:number; baseline_mean:number; baseline_std:number; z_score:number; reason:string }
export interface Explanation { cluster_id:number; statistical_reason:string; top_words:[string,number][]; note:string }
export interface Snapshot { created_at:string; item_count:number; analyzed_count:number; clusters:Cluster[]; anomalies:Anomaly[]; explanations:Explanation[]; parameters:Record<string,unknown> }

export async function getDashboard():Promise<{count:number;snapshot:Snapshot|null}> {
  const url = process.env.DATABASE_URL;
  if (!url) throw new Error('DATABASE_URL is not configured on the web server');
  const client = new Client({ connectionString:url, connectionTimeoutMillis:10000, ssl:{rejectUnauthorized:false} });
  // Supabase credentials are used server-side only. Prefer a dedicated read-only DB role in production.
  await client.connect();
  try {
    const count = await client.query<{count:string}>('SELECT COUNT(*)::text AS count FROM items');
    const exists = await client.query<{exists:boolean}>("SELECT to_regclass('public.analysis_snapshots') IS NOT NULL AS exists");
    const snapshot = exists.rows[0]?.exists ? await client.query<Snapshot>('SELECT created_at, item_count, analyzed_count, clusters, anomalies, explanations, parameters FROM analysis_snapshots ORDER BY id DESC LIMIT 1') : {rows:[] as Snapshot[]};
    return {count:Number(count.rows[0].count),snapshot:snapshot.rows[0]??null};
  } finally { await client.end(); }
}
