-- Envoi des deux mails à 22 h (Paris), à exécuter une fois dans Supabase : l'horaire de GitHub a plusieurs heures de retard.
-- Secret Vault `github_actions` : jeton GitHub limité à ce dépôt, permission Actions en écriture. S'il expire, les mails s'arrêtent.
-- pg_cron est en UTC : deux passages, seul celui de 22 h à Paris (été ou hiver) déclenche.
select cron.schedule('pokemon-prices-mails', '0 20,21 * * *', $$
  select net.http_post(
    url := 'https://api.github.com/repos/clemtoon/pokemon-prices/actions/workflows/' || w || '/dispatches',
    headers := jsonb_build_object('Authorization', 'Bearer ' || (select decrypted_secret from vault.decrypted_secrets where name = 'github_actions'),
                                  'Accept', 'application/vnd.github+json', 'User-Agent', 'pokemon-prices'),
    body := '{"ref":"main"}'::jsonb)
  from unnest(array['daily.yml', 'ebay.yml']) w
  where extract(hour from now() at time zone 'Europe/Paris') = 22
$$);
