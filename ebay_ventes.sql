-- À exécuter une fois dans Supabase, après gcc_ventes.sql. Lecture et corrections réservées au compte administrateur (app_metadata.admin).
create table public.ebay_ventes (
  id text primary key, titre text not null, carte text not null, serie text not null, carte_id text not null, edition text,
  societe_gradation text, note text, etat text, etat_source text, etat_ebay text,
  type_vente text not null check (type_vente in ('ENCHERE', 'DIRECT')), montant numeric not null, port numeric,
  offre_possible boolean not null default false, nb_offres int not null, date_fin timestamptz,
  statut text not null default 'suivie' check (statut in ('suivie', 'vendue', 'invendue', 'perdue', 'ecartee', 'ignoree')),
  url text not null, image_url text, photos text[], vu_le timestamptz not null default now(), created_at timestamptz not null default now()
);
comment on column public.ebay_ventes.offre_possible is 'le vendeur acceptait les offres : le prix payé peut être inférieur à montant';
comment on column public.ebay_ventes.date_fin is 'achat immédiat : moment de la détection si eBay ne donne pas la date, à un passage près';
alter table public.ebay_ventes enable row level security;
create policy "administrateur : lire les ventes" on public.ebay_ventes for select to authenticated
  using (statut in ('vendue', 'ignoree') and ((select auth.jwt()) -> 'app_metadata' -> 'admin') = 'true'::jsonb);
create index on public.ebay_ventes (statut, date_fin);
create index on public.ebay_ventes (statut, type_vente, vu_le);
create index on public.ebay_ventes (created_at);

create table public.ebay_passages (
  debut timestamptz primary key, fin timestamptz not null default now(), vues int not null, reconnues int not null, nouvelles int not null,
  vendues int not null, invendues int not null, perdues int not null, ecartees int not null, reportees int not null default 0, erreurs int not null
);
alter table public.ebay_passages enable row level security;
create policy "administrateur : lire les passages" on public.ebay_passages for select to authenticated using (((select auth.jwt()) -> 'app_metadata' -> 'admin') = 'true'::jsonb);

create view public.ebay_ventes_filtres with (security_invoker = true) as
select f.champ, f.valeur, count(*)::int ventes from public.ebay_ventes v
cross join lateral (values ('serie', v.serie), ('etat', v.etat), ('societe_gradation', v.societe_gradation), ('note', v.note), ('edition', v.edition), ('type_vente', v.type_vente)) f(champ, valeur)
where f.valeur is not null and v.statut = 'vendue' group by 1, 2;

-- lignes GCC récupérées par jour, pour l'onglet Suivi
create view public.gcc_jours with (security_invoker = true) as
select (created_at at time zone 'Europe/Paris')::date jour, count(*)::int nouvelles from public.gcc_ventes group by 1;

-- Corrections depuis la page : état, ou vente ignorée.
revoke insert, update, delete, truncate on public.ebay_ventes from anon, authenticated;
grant update (etat, etat_source, statut) on public.ebay_ventes to authenticated;
create policy "administrateur : corriger une vente" on public.ebay_ventes for update to authenticated
  using (statut in ('vendue', 'ignoree') and ((select auth.jwt()) -> 'app_metadata' -> 'admin') = 'true'::jsonb)
  with check (statut in ('vendue', 'ignoree') and ((select auth.jwt()) -> 'app_metadata' -> 'admin') = 'true'::jsonb);

-- Une annonce terminée ne change plus : un passage ne peut écraser ni un résultat ni une correction.
create function public.ebay_garder_resultat() returns trigger language plpgsql set search_path = '' as $$ begin
  if old.photos is null and new.photos is not null then old.photos := new.photos; return old; end if; -- seules des photos manquantes s'ajoutent après coup
  return null;
end $$;
create trigger garder_resultat before update on public.ebay_ventes for each row
  when (old.statut <> 'suivie' and current_user = 'service_role') execute function public.ebay_garder_resultat();
