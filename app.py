import io
import os
import time
import zipfile
import uuid
from datetime import datetime, timezone

import streamlit as st
from supabase import create_client, Client
from PIL import Image, ImageOps
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="학교 축제 디지털 사진관", page_icon="🖼️", layout="wide")

# ---------- Configuration ----------
def get_secret(name, default=None):
    try:
        return st.secrets.get(name, os.getenv(name, default))
    except Exception:
        return os.getenv(name, default)

SUPABASE_URL = get_secret("SUPABASE_URL")
SUPABASE_KEY = get_secret("SUPABASE_SERVICE_ROLE_KEY") or get_secret("SUPABASE_ANON_KEY")
BUCKET = get_secret("SUPABASE_BUCKET", "festival-photos")
ADMIN_PASSWORD = get_secret("ADMIN_PASSWORD", "")

def db_client() -> Client:
    if not SUPABASE_URL or not SUPABASE_KEY:
        st.error("Supabase 설정이 없습니다. README의 설치 및 설정 방법을 확인해 주세요.")
        st.stop()
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def signed_or_public_url(supabase, path):
    # Public bucket is recommended for this simple first version.
    try:
        return supabase.storage.from_(BUCKET).get_public_url(path)
    except Exception:
        return supabase.storage.from_(BUCKET).create_signed_url(path, 3600).get("signedURL", "")

def fetch_photos(supabase):
    result = supabase.table("photos").select("*").order("sort_order").execute()
    return result.data or []

def save_photo(supabase, uploaded, person_name):
    raw = uploaded.getvalue()
    photo_id = str(uuid.uuid4())
    safe_name = uploaded.name.replace("/", "_").replace("\\", "_")
    storage_path = f"{photo_id}/{safe_name}"
    content_type = uploaded.type or "application/octet-stream"
    supabase.storage.from_(BUCKET).upload(
        storage_path, raw, {"content-type": content_type, "upsert": "false"}
    )

    # Create a browser-friendly preview. RAW files are retained as originals;
    # preview conversion is best-effort and can be enabled with rawpy.
    preview_path = None
    try:
        if safe_name.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            im = Image.open(io.BytesIO(raw))
            im = ImageOps.exif_transpose(im)
            out = io.BytesIO()
            im.convert("RGB").save(out, format="JPEG", quality=90, optimize=True)
            preview_path = f"{photo_id}/preview.jpg"
            supabase.storage.from_(BUCKET).upload(
                preview_path, out.getvalue(),
                {"content-type": "image/jpeg", "upsert": "true"}
            )
        elif safe_name.lower().endswith((".cr2", ".cr3")):
            try:
                import rawpy
                with rawpy.imread(io.BytesIO(raw)) as raw_img:
                    rgb = raw_img.postprocess()
                im = Image.fromarray(rgb)
                out = io.BytesIO()
                im.save(out, format="JPEG", quality=88, optimize=True)
                preview_path = f"{photo_id}/preview.jpg"
                supabase.storage.from_(BUCKET).upload(
                    preview_path, out.getvalue(),
                    {"content-type": "image/jpeg", "upsert": "true"}
                )
            except Exception:
                preview_path = None
    except Exception:
        preview_path = None

    existing = fetch_photos(supabase)
    next_order = max([int(p.get("sort_order", 0)) for p in existing] or [0]) + 1
    row = {
        "id": photo_id,
        "person_name": person_name.strip(),
        "original_name": uploaded.name,
        "storage_path": storage_path,
        "preview_path": preview_path,
        "mime_type": content_type,
        "sort_order": next_order,
        "frame_style": (uuid.uuid5(uuid.NAMESPACE_DNS, photo_id).int % 8),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    supabase.table("photos").insert(row).execute()

def delete_photo(supabase, photo):
    paths = [photo.get("storage_path"), photo.get("preview_path")]
    paths = [p for p in paths if p]
    if paths:
        supabase.storage.from_(BUCKET).remove(paths)
    supabase.table("photos").delete().eq("id", photo["id"]).execute()

def update_name(supabase, photo_id, name):
    supabase.table("photos").update({"person_name": name.strip()}).eq("id", photo_id).execute()

def get_bytes(supabase, path):
    return supabase.storage.from_(BUCKET).download(path)

def make_zip(supabase, photos, preview=False):
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, p in enumerate(photos, 1):
            path = p.get("preview_path") if preview else p.get("storage_path")
            if not path:
                continue
            try:
                data = get_bytes(supabase, path)
                ext = ".jpg" if preview else os.path.splitext(p["original_name"])[1]
                label = "".join(c for c in (p.get("person_name") or f"photo_{idx}") if c not in '\\/:*?"<>|')
                zf.writestr(f"{idx:03d}_{label or 'photo'}{ext}", data)
            except Exception:
                continue
    mem.seek(0)
    return mem.getvalue()

# ---------- Visual styles ----------
st.markdown("""
<style>
.stApp { background: #171615; color: #f4efe6; }
.block-container { padding-top: 1.2rem; max-width: 1500px; }
.gallery-wall { background: radial-gradient(ellipse at top, #34302b 0%, #211f1d 48%, #151413 100%);
 border: 1px solid #51483d; border-radius: 18px; padding: 26px; }
.photo-card { background: #25211d; border-radius: 4px; padding: 10px 10px 0;
 box-shadow: 0 12px 25px rgba(0,0,0,.55); border: 5px ridge #a8864e; }
.photo-card img { width: 100%; height: 220px; object-fit: contain; background: #100f0e; display:block; }
.nameplate { text-align:center; padding: 9px 5px 11px; color:#e8d7b0; font-family: Georgia,serif;
 font-size: 15px; letter-spacing: .04em; background: linear-gradient(#28231d,#171513); }
.museum-title { text-align:center; color:#d7c39c; font-family: Georgia,serif; letter-spacing:.22em;
 font-size: 22px; margin: 0 0 20px; }
div[data-testid="stFileUploader"] { background:#25211d; padding:12px; border-radius:10px; }
</style>
""", unsafe_allow_html=True)

def admin_page():
    st.title("🖼️ 사진관 관리자")
    if not ADMIN_PASSWORD:
        st.warning("ADMIN_PASSWORD가 설정되지 않았습니다. 배포 전 반드시 설정하세요.")
    if "admin_ok" not in st.session_state:
        st.session_state.admin_ok = False
    if not st.session_state.admin_ok:
        pw = st.text_input("관리자 비밀번호", type="password")
        if st.button("관리자 로그인", type="primary"):
            if pw and pw == ADMIN_PASSWORD:
                st.session_state.admin_ok = True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")
        st.stop()

    supabase = db_client()
    photos = fetch_photos(supabase)
    st.caption(f"현재 등록된 사진: {len(photos)}장")

    with st.expander("사진 업로드", expanded=True):
        uploads = st.file_uploader(
            "사진 파일 선택 (JPG, JPEG, PNG, WEBP / CR2·CR3는 서버 RAW 변환 지원 시 미리보기 생성)",
            type=["jpg", "jpeg", "png", "webp", "cr2", "cr3"],
            accept_multiple_files=True,
        )
        if uploads:
            st.info(f"{len(uploads)}개 파일 선택됨. 아래에서 사진별 이름을 입력하세요.")
            names = {}
            cols = st.columns(2)
            for i, up in enumerate(uploads):
                with cols[i % 2]:
                    st.write(f"**{up.name}**")
                    names[up.name] = st.text_input("사진 속 인물 이름", key=f"name_{up.name}_{i}")
            if st.button("선택한 사진 등록", type="primary"):
                progress = st.progress(0)
                for i, up in enumerate(uploads):
                    try:
                        save_photo(supabase, up, names.get(up.name, ""))
                    except Exception as e:
                        st.error(f"{up.name} 업로드 실패: {e}")
                    progress.progress((i + 1) / len(uploads))
                st.success("업로드 작업이 끝났습니다. 목록을 새로 불러옵니다.")
                st.rerun()

    st.subheader("등록된 사진 관리")
    if not photos:
        st.info("아직 등록된 사진이 없습니다.")
    for p in photos:
        with st.container(border=True):
            c1, c2, c3 = st.columns([1, 3, 1])
            with c1:
                path = p.get("preview_path") or p.get("storage_path")
                try:
                    c1.image(signed_or_public_url(supabase, path), use_container_width=True)
                except Exception:
                    c1.caption("미리보기 없음")
            with c2:
                st.write(f"**{p.get('original_name','사진')}**")
                new_name = st.text_input("이름", value=p.get("person_name", ""), key=f"edit_{p['id']}")
                if st.button("이름 저장", key=f"save_{p['id']}"):
                    update_name(supabase, p["id"], new_name)
                    st.success("이름을 수정했습니다.")
                    st.rerun()
                st.caption(f"전시 순서: {p.get('sort_order', '-')}")
            with c3:
                if st.button("사진 삭제", key=f"del_{p['id']}", type="secondary"):
                    st.session_state[f"confirm_{p['id']}"] = True
                if st.session_state.get(f"confirm_{p['id']}"):
                    st.warning("정말 삭제할까요?")
                    if st.button("삭제 확인", key=f"yes_{p['id']}", type="primary"):
                        delete_photo(supabase, p)
                        st.success("삭제했습니다.")
                        st.rerun()

    st.subheader("전체 사진 다운로드")
    a, b = st.columns(2)
    with a:
        if photos:
            if st.button("원본 파일 ZIP 만들기"):
                with st.spinner("원본 파일을 모으는 중입니다..."):
                    st.session_state.original_zip = make_zip(supabase, photos, False)
            if st.session_state.get("original_zip"):
                st.download_button("원본 ZIP 다운로드", st.session_state.original_zip,
                                   "festival_originals.zip", "application/zip")
    with b:
        if photos:
            if st.button("전시용 JPG ZIP 만들기"):
                with st.spinner("JPG 파일을 모으는 중입니다..."):
                    st.session_state.preview_zip = make_zip(supabase, photos, True)
            if st.session_state.get("preview_zip"):
                st.download_button("JPG ZIP 다운로드", st.session_state.preview_zip,
                                   "festival_jpg_previews.zip", "application/zip")

def display_page():
    supabase = db_client()
    # Refresh every 5 seconds to pick up uploads/name edits/deletions from another device.
    st_autorefresh(interval=5000, key="gallery_refresh")
    photos = fetch_photos(supabase)
    st.markdown('<div class="museum-title">SCHOOL FESTIVAL · PHOTO EXHIBITION</div>', unsafe_allow_html=True)
    if not photos:
        st.markdown('<div class="gallery-wall" style="text-align:center;padding:100px;color:#c9b995">전시할 사진을 준비하고 있습니다.</div>', unsafe_allow_html=True)
        return

    per_page = 6
    pages = [photos[i:i+per_page] for i in range(0, len(photos), per_page)]
    if "slide_started" not in st.session_state:
        st.session_state.slide_started = time.time()
    page_index = int((time.time() - st.session_state.slide_started) // 10) % len(pages)
    current = pages[page_index]

    # CSS slide-in effect. Current group changes every 10 seconds.
    st.markdown("""
    <style>
    @keyframes galleryEnter { from { transform: translateX(7%); opacity:.2; }
      to { transform:translateX(0); opacity:1; } }
    .gallery-enter { animation: galleryEnter .9s ease-out both; }
    </style>
    """, unsafe_allow_html=True)
    st.markdown('<div class="gallery-wall gallery-enter">', unsafe_allow_html=True)
    cols = st.columns(3, gap="large")
    for idx, p in enumerate(current):
        with cols[idx % 3]:
            path = p.get("preview_path") or p.get("storage_path")
            url = signed_or_public_url(supabase, path)
            try:
                st.image(url, use_container_width=True)
            except Exception:
                st.warning("사진을 불러오지 못했습니다.")
            st.markdown(
                f'<div class="nameplate">{(p.get("person_name") or "").replace("<","&lt;").replace(">","&gt;")}</div>',
                unsafe_allow_html=True
            )
    st.markdown("</div>", unsafe_allow_html=True)
    st.caption(f"{page_index+1} / {len(pages)}")

mode = st.query_params.get("mode", "admin")
if mode == "display":
    display_page()
else:
    admin_page()
