# عقد النشرة — `nashra/1`

النشرة أول مكان بيتكلم فيه العالم بجمل. والجملة هي المكان اللي الرقم فيه بيفقد مصدره،
فالعقد هنا ميكانيكي مش دليل أسلوب: القاعدة اللي مالهاش فحص في `engine/newsletter.py`
مالهاش وجود.

النسخة المقروءة آليًا: `data/pipeline/newsletter-contract.json`. السجل اللي بيتقرأ منه
المصادر: `data/pipeline/source-register.json`. الفيكسترة: `tools/newsletter_sample.py`.
الفحص: `tests/test_newsletter_contract.py`.

## الوحدة

نشرة واحدة = **حدث** + **وقت** + **أرقام** + **ادعاءات** + **مصادر**.
`build_issue` بتبنيها من لقطة حالة لعبة ثابتة، وبتترفض كلها لو الفحص رجّع مشكلة واحدة.

## الحدث والوقت

| الحقل | معناها |
| --- | --- |
| `event.kind` | نوع الحدث (`demographic_bulletin` أول واحد) |
| `event.where` / `where_name_ar` | المقعد اللي النشرة عنه |
| `event.what_ar` | الحدث بجملة واحدة |
| `issue.tick` | رقم التكة |
| `issue.snapshot.state_digest` | بصمة اللقطة اللي النشرة اتولدت منها |
| `issue.snapshot.engine_commit` | الالتزام اللي ولّدها |
| `issue.snapshot.snapshot_file` / `ticks_run` / `seed` | من إيه وإزاي تتولّد تاني |

الوقت في اللعبة هو رقم التكة. مفيش تاريخ حقيقي في النشرة، ومفيش تحويل صامت من تكة لتاريخ.

## الرقم

كل رقم بيحمل: `id` · `field` · `value` · `display` · `digits` · `unit` · `source` ·
`source_id` · `measured_year` · `definition` · `kind` · `coverage` · `basis` · `tick` · `inputs`.

- الوحدة والمصدر وسنة القياس والتعريف **بتتقرأ** من `data/fields.csv` وسجل البلد المستورد.
  مفيش رقم ولا نص مصدر مكتوب في الكود.
- **الغياب مش صفر.** قراءة ناقصة: `value = null` و`coverage = missing` و`display = «غير معروف»`.
  الصفر قياس، والغياب مش قياس.
- **المحسوب بيسمّي مدخلاته** وبياخد الأضعف بين تغطياتها، ومصدره بيقول إنه محسوب من المدخلات
  مش قراءة مستقلة.
- **الحساب المعروض لازم يطابق مدخلاته في حدود التقريب المعلنة.** الرقم المحسوب بيحفظ
  مدخلاته غير المقرّبة في `exact_inputs`، وبيقيس الفرق بين ناتج المدخلات المعروضة وناتجه
  في `rounding.display_gap`. ٢٩.١ ناقص ١٤.٩ بتطبع ١٤.٢، والرقم المحسوب من ٢٩.١٤ و١٤.٨٧
  بيطبع ١٤.٣ — الاتنين صح، والجملة اللي بتحمل الرقم لازم تقول إن الحساب على القيم غير
  المقرّبة، وإلا النشرة بتترفض.
- `basis` بيقول الرقم جه من إيه: `reading` (قراءة المستورد) · `tick` (قراءة بعد تكة) ·
  `computed` (حساب على أرقام النشرة).

## الادعاء

كل ادعاء: `id` · `text_ar` · `numbers` · `assertion` · `publishable` · `not_publishable_because`.

- **ادعاء من غير رقم مرفوض.** `numbers` لازم تشاور على أرقام موجودة في نفس النشرة.
- **كل عدد في النص محمول.** أي عدد مكتوب في `text_ar` لازم يكون قيمة معروضة لرقم من أرقامه،
  أو سنة قياس، أو رقم تكة. عدد في النص مش محمول = النشرة مرفوضة. القاعدة دي هي اللي بتمنع
  «الزيادة الطبيعية ١٥٪» إن مفيش رقم بيقول ١٥.

## المصدر

| الحقل | معناها |
| --- | --- |
| `id` | معرّف المصدر اللي الأرقام بتشاور عليه |
| `license` / `license_url` | الترخيص |
| `attribution_ar` | نص الإسناد اللي الرخصة بتطلبه |
| `arsenal_record` / `arsenal_verdict` | سجل أرسنال وحكمه: `allowed` · `not_decided` · `refused` |
| `checked_on` | تاريخ الفحص |

مصدر حكمه `not_decided` أو `refused` **مابيتشالش**: الادعاء اللي بيسند عليه بيتعلّم
`publishable = false` والسبب بيتكتب. النشرة بتوري اللي اترفض، مش بتخفيه.

## العالم dummy

`data_status = dummy`، وكل ادعاء `publishable = false` بسببه، مهما كانت أرقامه سليمة.
البيانات الوهمية بتفضل مقروءة ومفحوصة، ومابتنشرش.

## اللي العقد مابيعملهوش

- **مابيحكمش على صحة الادعاء.** الحكم على الادعاءات (المصدر، صحة القياس، الاختبار، جاهزية
  الدمج) دور بلاك بوكس. النشرة مابتشهدش لنفسها، وما فيهاش حقل `status` ولا `verdict`.
- **مابيولّدش صوت ولا كابشن ولا فيديو.** ده مسار ContentKit، وبره الشريحة دي.

## الرفض

`build_issue` بترمي `NewsletterRefused` ومعاها كل المشاكل، قبل ما النشرة تبقى نشرة:

| القاعدة | اللي بيمسكها |
| --- | --- |
| رقم من غير مصدر | `test_a_number_without_a_source_is_refused` |
| ادعاء من غير رقم | `test_a_claim_with_no_number_is_refused` |
| عدد في النص مش محمول | `test_a_numeral_no_number_carries_is_refused` |
| مصدر مش في السجل | `test_an_unregistered_source_is_refused` |
| مصدر من غير ترخيص | `test_the_build_refuses_an_issue_that_breaks_the_contract` |
| غياب مكتوب صفر | `test_an_absent_reading_is_unknown_and_never_zero` |
| dummy بينشر | `test_a_dummy_world_publishes_nothing` |
| اللقطة بتتحرك | `test_the_snapshot_and_the_issue_are_the_same_on_every_build` |
| حساب معروض مش مطابق لمدخلاته | `test_the_displayed_arithmetic_agrees_within_the_declared_rounding` |
| مدخلات مقرّبة من غير ما تتسجل غير المقرّبة | `test_the_computed_number_keeps_its_unrounded_inputs_and_says_so` |

## الأدلة

`docs/pipeline/evidence/` — النشرة المولّدة، سجل أرسنال، وحكم بلاك بوكس، مع `README.md`
بيقول إزاي يتولّدوا تاني، وبيسجل صريح إن الحكم اتطبق بسكربت
`tools/blackbox_newsletter_judge.py` بقواعد بلاك بوكس مش بمحرك بلاك بوكس نفسه.
