-- Supabase SQL Editor에서 실행하세요.
create table if not exists public.photos (
  id text primary key,
  person_name text not null default '',
  original_name text not null,
  storage_path text not null,
  preview_path text,
  mime_type text,
  sort_order bigint not null,
  frame_style integer not null default 0,
  created_at timestamptz not null default now()
);

create index if not exists photos_sort_order_idx on public.photos(sort_order);

-- 이 첫 버전은 서버 측 service role key로 DB와 Storage를 조작합니다.
-- service role key는 절대로 브라우저 코드나 공개 GitHub 저장소에 넣지 마세요.
-- 아래 버킷은 공개 읽기를 허용해 전시 화면에서 이미지 URL을 간단히 표시합니다.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'festival-photos',
  'festival-photos',
  true,
  52428800,
  array['image/jpeg','image/png','image/webp','image/x-canon-cr2','image/x-canon-cr3','application/octet-stream']
)
on conflict (id) do update set public = true, file_size_limit = 52428800;
