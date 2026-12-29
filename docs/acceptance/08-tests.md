# 08 — مقام الاختبارات

مولّد من `tools/test_count.py`. الأرقام من مشغّل `unittest` نفسه، مش من عدّ سطور المخرجات.

| البند | القيمة |
|---|---|
| الالتزام اللي الاختبارات اشتغلت عليه | `63dbfe7ec09dbf8708ca6469f433d6d6b0f6aa20` |
| الـbase commit المسجل | `b36e3a12d25f87a65619942394d95cef038736d5` |
| الشجرة كانت نضيفة قبل التشغيل | أيوه — والاختبارات اتشغلت قبل توليد أي ملف قبول |
| اختبارات مجموعة | 83 |
| نجحت | 83 |
| فشلت | 0 |
| أخطاء | 0 |
| اتخطّت | 0 |
| كود الخروج | 0 |

## الملفات

- `tests/test_acceptance_counts.py`
- `tests/test_datasets.py`
- `tests/test_formula_types.py`
- `tests/test_formulas_move.py`
- `tests/test_importer.py`
- `tests/test_layer_rule.py`
- `tests/test_no_design_numbers.py`
- `tests/test_page_inventory.py`
- `tests/test_phase1_population.py`
- `tests/test_runner.py`
- `tests/test_store.py`
- `tests/test_tick.py`
- `tests/test_unknowns.py`
- `tests/test_values_fingerprint.py`
- `tests/test_values_payload.py`

المقام هو 83 اختبار في 15 ملفات، وكلهم بيشتغلوا على نفس الالتزام المكتوب فوق. مفيش اختبار متخطّى.

**وقراءة الشجرة بتتاخد قبل ما الـsuite تشتغل،** و`__pycache__` و`.pyc` مش داخلين فيها: الـsuite نفسها بتعيد كتابتهم وقت الاستيراد، فلو دخلوا القراءة يبقى الحكم بيتغير بالمفسّر مش بالشجرة، ونفس الالتزام يتقري نضيف على جهاز ومتسخ على التاني. و08 و07 هما الملفين اللي بيسجّلوا الشجرة اللي اشتغلوا عليها، فالالتزام فيهم بيتحرك مع كل توليد، وده مقصود: التشغيل بيسبق الكتابة، فالالتزام اللي بيحمل الملف هو اللي بعده. والباقي مثبّت على الـbase.

