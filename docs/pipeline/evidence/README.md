# أدلة مسار النشرة — محفوظة جوه الفرع

الشريحة دي بتثبت المسار: عقد نشرة واحد → مصدر اتقيّم في أرسنال → نشرة مولّدة من لقطة لعبة ثابتة → حكم بلاك بوكس على كل ادعاء.

| الملف | إيه هو |
| --- | --- |
| `issue.json` | النشرة نفسها، مولّدة بـ`tools/newsletter_sample.py` من `world/dummy-world.json` عند ٦ تكات |
| `arsenal-source-record.json` / `.md` | تقييم أرسنال للمصدر الواحد (World Bank WDI): الأصل، الترخيص، الفحص الحيّ، المخاطر، الحكم |
| `blackbox-judgment.json` / `.md` | حكم بلاك بوكس على الأرقام الأربعة والادعاءات الأربعة |
| `../../tools/blackbox_newsletter_judge.py` | السكربت اللي طبّق الحكم |

## إيه اللي اتحكم بالظبط

**الحكم اتطبق بسكربت `tools/blackbox_newsletter_judge.py` بقواعد بلاك بوكس — `blackbox.provenance` و`docs/CLAIMS-VIEW.md` القسم ٣ — ومش بمحرك بلاك بوكس نفسه.** محرك بلاك بوكس بيقرأ شجرة كود، والنشرة دي بيانات. اللي اتنفذ هو حكمه، مش ماسحه، والحكم بيكتب ده في جسمه (`what_this_is_not`).

التزام بلاك بوكس اللي القواعد اتقرأت منه مسجّل في `blackbox-judgment.json` تحت `blackbox_commit`، والعلاقة برأس `master` مسجّلة تحت `blackbox_master`: وقت الفحص (`2027-01-02T17:17:55+02:00`) كان رأس `master` على الريموت هو `94945b3` نفسه، أي إن التزام القواعد هو **الحالي** مش نسخة أقدم، وصفر التزامات بينهم، وملفات القواعد (`docs/CLAIMS-VIEW.md` · `blackbox/provenance.py`) ما اتغيرتش.

`0e92035` مش رأس `master` دلوقتي: هو `master` بتاريخ ٢٠٢٧-٠١-٠١ (PR #37) و**سلف** لـ`94945b3` بـ٧ التزامات، مش العكس.

## إزاي يتولّد من الأول

```bash
python3 tools/newsletter_sample.py --ticks 6 --out docs/pipeline/evidence/issue.json
python3 tools/blackbox_newsletter_judge.py --blackbox-root /path/to/Blackbox \
    --issue docs/pipeline/evidence/issue.json \
    --out docs/pipeline/evidence/blackbox-judgment.json \
    --suite-ran N --suite-passed N --suite-failed 0 \
    --suite-commit <الالتزام> --suite-at <الوقت> --generated-at <الوقت>
```

اللقطة ثابتة: `issue.json` بيحمل `state_digest` وبصمة النشرة مثبّتة في `tests/test_newsletter_contract.py`، فأي حركة في المحرك بتفشّل الاختبار.

## حدود الحكم

- **صفر PROVEN.** الأرقام: ٣ `unverified` و١ `measured_this_run` و٠ `carried_verified`.
- الفجوات الثلاث المسمّاة في `blackbox-judgment.json`: تاريخ السحب مش مسجل · UN DESA `not_decided` · البيانات dummy.
- **تعبئة `retrieved_on` و`dataset_version` لوحدها مش بترفع أي ادعاء لـPROVEN**: بترفع أرقام WDI من `unverified` لـ`carried_verified`، لكن الادعاءات تفضل PARTIAL لأن البيانات dummy وUN DESA لسه `not_decided`.
- النشرة مافيهاش `status` ولا `verdict` بقصد: الحكم بره النشرة، والنشرة مابتشهدش لنفسها.
