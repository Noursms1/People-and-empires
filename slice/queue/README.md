# صفحة طابور الطلبات

الصفحة بترسم اللي المحرك كتبه ومابتقررش حاجة. الملفات اللي بتقراها مولّدة ومش في الريبو:

```bash
python3 tools/make_places.py            # world/dummy-places.json (1746 موضع)
python3 tools/queue_slice.py build      # slice/queue/state.json
python3 tools/queue_slice.py render     # slice/queue/page.json + page-full.json
```

بعدها قدّم الريبو من جذره (`python3 -m http.server`) وافتح
`slice/queue/index.html`؛ و`?page=page-stage1.json` بيفتح نسخة تانية من الحمولة، و`?focus=MAR`
بيزوّم على دولة.

القرارات مش من المتصفح: `tools/queue_slice.py decide` بيسجلها في السجل بتكته، والصفحة بترسم السجل.
