-- Enforce the Free plan's monthly saved-report limit at the database boundary.
-- Beta mode defaults to true so applying this migration does not change current
-- public-beta behavior. The owner must disable it explicitly before ending beta.

create table if not exists public.productpulse_settings (
  singleton boolean primary key default true check (singleton),
  public_beta_mode boolean not null default true,
  updated_at timestamptz not null default now()
);

insert into public.productpulse_settings (singleton, public_beta_mode)
values (true, true)
on conflict (singleton) do nothing;

alter table public.productpulse_settings enable row level security;
revoke all on table public.productpulse_settings from public, anon, authenticated, service_role;

create or replace function public.enforce_free_research_report_limit()
returns trigger
language plpgsql
security definer
set search_path = ''
as $function$
declare
  beta_mode boolean;
  subscription_status text;
  existing_reports bigint;
begin
  -- The authenticated caller may only create a report for their own account.
  if auth.uid() is null or auth.uid() <> new.user_id then
    raise exception 'Report owner must match the authenticated user.'
      using errcode = '42501';
  end if;

  -- Do not trust a client-supplied created_at value for quota accounting.
  new.created_at := pg_catalog.clock_timestamp();

  select settings.public_beta_mode
    into beta_mode
    from public.productpulse_settings as settings
   where settings.singleton = true;

  -- A missing settings row is a configuration error, not permission to bypass
  -- the quota. The migration inserts the beta-safe row above.
  if beta_mode is null then
    raise exception 'ProductPulse settings are missing; report saving is paused.'
      using errcode = '55000';
  end if;

  if beta_mode then
    return new;
  end if;

  -- Serialize inserts for this account to prevent concurrent requests from
  -- both using the same final Free-plan report slot.
  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended(new.user_id::text, 0)
  );

  -- Refresh the trusted timestamp after any lock wait at a month boundary.
  new.created_at := pg_catalog.clock_timestamp();

  select subscription.status
    into subscription_status
    from public.subscriptions as subscription
   where subscription.user_id = new.user_id;

  if subscription_status in ('active', 'trialing') then
    return new;
  end if;

  select count(*)
    into existing_reports
    from public.research_reports as report
   where report.user_id = new.user_id
     and report.created_at >= pg_catalog.date_trunc('month', new.created_at)
     and report.created_at < (
       pg_catalog.date_trunc('month', new.created_at) + interval '1 month'
     );

  if existing_reports >= 2 then
    raise exception 'Free plan allows at most 2 saved research reports per calendar month.'
      using errcode = 'P0001';
  end if;

  return new;
end;
$function$;

revoke all on function public.enforce_free_research_report_limit() from public, anon, authenticated, service_role;

drop trigger if exists enforce_free_research_report_limit on public.research_reports;
create trigger enforce_free_research_report_limit
before insert on public.research_reports
for each row
execute function public.enforce_free_research_report_limit();
