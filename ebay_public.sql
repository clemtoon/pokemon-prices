-- Ouvre à la page web la lecture des enchères eBay vendues (et d'elles seules). Écriture toujours refusée.
create policy "lecture publique des ventes" on public.ebay_ventes for select to anon, authenticated using (statut = 'vendue');
create view public.ebay_ventes_filtres with (security_invoker = true) as
select f.champ, f.valeur, count(*)::int ventes from public.ebay_ventes v
cross join lateral (values ('serie', v.serie), ('etat', v.etat), ('societe_gradation', v.societe_gradation), ('note', v.note), ('edition', v.edition)) f(champ, valeur)
where f.valeur is not null and v.statut = 'vendue' group by 1, 2;
