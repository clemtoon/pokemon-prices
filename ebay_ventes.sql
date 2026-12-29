-- À exécuter une fois dans Supabase. RLS sans règle : illisible avec la clé publique.
create table public.ebay_ventes (
  id text primary key, titre text not null, carte text not null, serie text not null, carte_id text not null, edition text,
  societe_gradation text, note text, etat text, etat_ebay text, montant numeric not null, port numeric, nb_offres int not null,
  fin_enchere timestamptz not null, statut text not null check (statut in ('suivie', 'vendue', 'invendue', 'perdue')),
  url text not null, image_url text, created_at timestamptz not null default now()
);
alter table public.ebay_ventes enable row level security;
create index on public.ebay_ventes (statut, fin_enchere);

-- select * from ebay_prix where carte ilike 'ectoplasma' and serie = 'Fossile';
create view public.ebay_prix with (security_invoker = true) as
select serie, carte_id, carte, coalesce(edition, 'non précisée') edition,
       coalesce(societe_gradation || ' ' || coalesce(note, '?'), etat, 'état inconnu') etat, count(*) ventes, min(montant) mini,
       percentile_cont(0.5) within group (order by montant) mediane, max(montant) maxi, max(fin_enchere)::date derniere
from public.ebay_ventes where statut = 'vendue' group by 1, 2, 3, 4, 5;
