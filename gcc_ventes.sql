-- Table des ventes GCC, à créer dans Supabase avant ebay_ventes.sql. Lecture publique, écriture par la clé secrète seulement.
create table public.gcc_ventes (
  id uuid primary key, carte text not null, carte_id text, serie text, extension text, langue text, annee int, edition text, rarete text, variante text,
  societe_gradation text, note text, note_details text, num_certificat text, population int,
  date_vente timestamptz not null, fin_enchere timestamptz, montant numeric(10,2), type_vente text, nb_offres int,
  item_id uuid, url text, image_url text, created_at timestamptz not null default now()
);
comment on column public.gcc_ventes.date_vente is 'soldAt GCC : pour une enchère, peut tomber quelques jours après fin_enchere';
create index gcc_ventes_carte_idx on public.gcc_ventes (serie, carte_id, langue, date_vente desc);
create index gcc_ventes_date_idx on public.gcc_ventes (date_vente desc);
alter table public.gcc_ventes enable row level security;
create policy "lecture publique" on public.gcc_ventes for select to anon, authenticated using (true);
revoke insert, update, delete, truncate, references, trigger on public.gcc_ventes from anon, authenticated;

-- valeurs possibles de chaque filtre, avec leur nombre de ventes
create view public.gcc_ventes_filtres with (security_invoker = true) as
select f.champ, f.valeur, count(*)::int ventes from public.gcc_ventes v
cross join lateral (values ('serie', v.serie), ('langue', v.langue), ('societe_gradation', v.societe_gradation), ('note', v.note), ('edition', v.edition)) f(champ, valeur)
where f.valeur is not null group by 1, 2;
revoke all on public.gcc_ventes_filtres from anon, authenticated;
grant select on public.gcc_ventes_filtres to anon, authenticated;
