# 침묵 편향 연구소

설문 결과에서 보이지 않는 미응답자의 영향력을 분석하는 Streamlit 웹앱입니다.

## 기능

- CSV 업로드와 한국어 인코딩 지원
- 결론 반전 임계점 계산
- Monte Carlo 기반 결론 생존 확률 분석
- 그룹별 응답률과 대표성 시각화
- 결론 취약성 점수와 개선 권고
- HTML 및 CSV 결과 보고서 다운로드

## 실행

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

업로드 파일은 세션에서만 처리하며 별도로 저장하지 않습니다.
