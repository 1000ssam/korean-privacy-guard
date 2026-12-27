# 별도 시험

플러그인을 만든 쪽과 따로 만든 시험입니다. 이름과 번호는 모두 지어낸 것입니다. 저장소 맨 위에서 실행합니다(시험 환경에 pandas, openpyxl 필요).

- `python eval/fuzz.py plugin 900 1` : 무작위 표에서 누출, 빠진 학생, 잘못된 연결, 잘못된 줄 쓰기를 셉니다. 끝 숫자는 씨앗값입니다.
- `python eval/fuzz.py plugin 500 11 xls,cell8,cell,html,xml,biff5` : 같은 시험을 옛 형식으로 저장한 표로 하고, xlsx로 저장했을 때와 답이 같은지도 셉니다(xlwt 필요).
- `python eval/hookfuzz.py plugin 1500 1` : 훅이 학생 표를 막고 무관한 표를 통과시키는지 봅니다.
- `python eval/score.py plugin eval/cases eval/truth <결과 폴더>` : 누가기록 36묶음을 채점합니다. 경로는 전체 경로로 적습니다(상대 경로면 훅이 파일을 찾지 못해 모두 통과로 셉니다).
