# 학교 축제 디지털 사진관 (초기 MVP)

## 제공 기능
- `/` : 관리자 로그인 및 사진 관리
- `/?mode=display` : 전시 전용 화면
- Supabase Storage에 원본 파일 저장
- Supabase DB에 이름, 순서, 파일 경로 저장
- 6장 단위 전시, 10초 단위 페이지 변경
- JPG/PNG/WEBP 미리보기 생성
- CR2/CR3는 `rawpy` 설치 및 배포 환경 호환 시 JPG 미리보기 변환 시도
- 원본 ZIP / 전시용 JPG ZIP 다운로드

## 1. Supabase 준비
1. Supabase에서 새 프로젝트를 만듭니다.
2. SQL Editor에서 `supabase_setup.sql` 내용을 실행합니다.
3. Project Settings > API에서 Project URL과 `service_role` 키를 확인합니다.
4. `service_role` 키는 절대 GitHub 공개 저장소에 올리지 않습니다.

## 2. Streamlit 설정
`.streamlit/secrets.toml.example`을 `.streamlit/secrets.toml`로 복사한 뒤 값을 입력합니다.

필수 값:
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `ADMIN_PASSWORD`

`secrets.toml`은 GitHub에 커밋하지 마세요. Streamlit Community Cloud를 사용한다면 앱의 Settings > Secrets에 같은 값을 등록합니다.

## 3. 로컬 실행
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

관리자 화면: `http://localhost:8501/`
전시 화면: `http://localhost:8501/?mode=display`

## 4. 배포
1. 코드를 GitHub 저장소에 올립니다. `.streamlit/secrets.toml`은 제외합니다.
2. Streamlit Community Cloud에서 저장소를 연결해 배포합니다.
3. Streamlit Cloud의 Secrets에 Supabase 설정을 입력합니다.
4. 배포 URL 뒤에 `?mode=display`를 붙인 주소를 전자칠판에서 엽니다.
5. 관리자 노트북은 기본 배포 URL을 엽니다.

두 기기는 서로 다른 인터넷을 사용해도 인터넷 접속만 가능하면 같은 Supabase 프로젝트 데이터를 사용합니다.

## 중요: 실제 축제 전 테스트
- 이 코드는 초기 MVP이며, 실제 행사 전에 반드시 두 기기에서 동시 테스트해야 합니다.
- 관리자 페이지는 현재 간단한 비밀번호 게이트입니다. 배포 시 강력한 비밀번호를 사용하고, 앱 URL을 아는 사람에게 공유하지 마세요.
- service role 키를 서버에서만 사용하므로 코드에 키를 하드코딩하지 마세요.
- 사진은 공개 Storage 버킷에 저장됩니다. 행사 사진 공개에 동의받았더라도, 비공개 전시가 필요하면 signed URL 방식과 권한 정책으로 변경해야 합니다.
- 현재 전시 화면은 5초마다 데이터를 다시 확인합니다. 따라서 완전한 푸시 방식이 아니라 최대 약 5초 지연의 자동 반영입니다.
- 슬라이드 페이지 계산은 10초 간격이며 Streamlit의 재실행 주기에 따라 전환 시점이 약간 달라질 수 있습니다.
- CR2/CR3 변환은 배포 환경에서 rawpy/libraw 지원 여부에 영향을 받습니다. RAW 샘플 파일로 반드시 검증하세요. 변환이 실패해도 원본은 저장되지만 미리보기는 표시되지 않을 수 있습니다.
- 파일 개수 제한은 앱에서 두지 않았지만, Supabase 저장 용량·업로드 크기·요금제 한도는 적용됩니다.
- 현재 액자 스타일은 데이터에 스타일 번호를 저장하는 기반을 포함합니다. 본격적인 액자 CSS 테마와 16:9 전자칠판 최적화는 실제 화면 해상도를 확인한 뒤 보정하는 것을 권장합니다.
