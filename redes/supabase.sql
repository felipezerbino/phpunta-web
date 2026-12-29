-- Reloj puntual para las publicaciones de redes (aplicado el 29-dic-2026 en phpunta-operaciones).
-- GitHub corre sus relojes con horas de demora; Supabase (pg_cron) no. Cada 2 minutos mira si a alguna
-- hora de redes_disparos le llegó el momento y, si sí, despierta el workflow "redes.yml" de phpunta-web.
-- Necesita en Supabase › Vault un secreto llamado github_redes_token (token de GitHub con permiso
-- "Actions: Read and write" sobre felipezerbino/phpunta-web). Sin ese secreto no hace nada.
-- Desde el backend v2.955 también está en index.js (migraciones 213a-c): para sacarlo del todo, primero sacarlas de ahí, si no
-- el próximo arranque lo recrea. Para PAUSAR alcanza con el cron.unschedule.
-- Volver atrás: select cron.unschedule('redes_disparar'); drop function public.redes_disparar(); drop table public.redes_disparos;

create extension if not exists pg_cron;
create extension if not exists pg_net;

create table if not exists public.redes_disparos (
  id text primary key,              -- el id de la publicación en redes/cola/<id>.json
  cuando timestamptz not null,      -- hora de publicar (UTC)
  disparado_at timestamptz,         -- cuándo se despertó a GitHub
  pedido_id bigint                  -- id del pedido de pg_net (respuesta en net._http_response)
);
alter table public.redes_disparos enable row level security;
revoke all on public.redes_disparos from anon, authenticated;

create or replace function public.redes_disparar() returns void
language plpgsql security definer set search_path = public, extensions, pg_temp as $$
declare tok text; r record; req bigint;
begin
  select decrypted_secret into tok from vault.decrypted_secrets where name = 'github_redes_token' limit 1;
  if tok is null or tok = '' then return; end if;
  for r in select id from public.redes_disparos
           where disparado_at is null and cuando <= now() and cuando > now() - interval '6 hours'
           order by cuando limit 5 loop
    select net.http_post(
      url := 'https://api.github.com/repos/felipezerbino/phpunta-web/actions/workflows/redes.yml/dispatches',
      headers := jsonb_build_object('Authorization', 'Bearer ' || tok, 'Accept', 'application/vnd.github+json',
                                    'User-Agent', 'phpunta-redes', 'Content-Type', 'application/json'),
      body := jsonb_build_object('ref', 'main', 'inputs', jsonb_build_object('modo', 'publicar', 'id', r.id))
    ) into req;
    update public.redes_disparos set disparado_at = now(), pedido_id = req where id = r.id;
  end loop;
end $$;
revoke all on function public.redes_disparar() from public, anon, authenticated;

select cron.schedule('redes_disparar', '*/2 * * * *', 'select public.redes_disparar()')
where not exists (select 1 from cron.job where jobname = 'redes_disparar');

-- Las horas de las publicaciones (una fila por archivo de redes/cola):
insert into public.redes_disparos (id, cuando) values
  ('2026-12-30-fin-de-ano',       '2026-12-30T15:30:00Z'),
  ('2026-12-31-feliz-2027',       '2026-12-31T15:30:00Z'),
  ('2027-01-05-cuantos',          '2027-01-05T15:30:00Z'),
  ('2027-01-06-cap-ferrat-wifi',  '2027-01-06T15:30:00Z')
on conflict (id) do update set cuando = excluded.cuando;
