---
id: formula-constants
type: generated
---

# معاملات المعادلات: من ملف القيم، مش من الكود

الملف ده **مطبوع** من `config/values/v0.4.json` بالكود `tools/gen_formula_docs.py`. مفيش رقم هنا مكتوب بإيد: أي تغيير في المعاملات بيتم في ملف القيم، والوثيقة بتتطبع تاني.

بصمة النسخة: `fdc02920c56cc0b45aa1c8b9ff0353f6711793acf6767f8598b81b90753812c6`.

القاعدة: `engine/derive.py` و`engine/tick.py` مافيهمش رقم تصميم. اختبار `tests/test_no_design_numbers.py` بيفحص الملفين ويفشل على أي رقم بره قائمة مسموحة (صفر، واحد، اتنين، 12 شهر، 100 في المية، ووحدات التقرير).

| النظام | المعامل | القيمة | الوحدة | معناه |
|---|---|---|---|---|
| satisfaction | weight_food | 0.2 | share of the score out of 1.00 | weight of the food score in satisfaction |
| satisfaction | weight_jobs | 0.18 | share | weight of the jobs score |
| satisfaction | weight_security | 0.15 | share | weight of the security score |
| satisfaction | weight_services | 0.15 | share | weight of the services score |
| satisfaction | weight_corruption | 0.12 | share | weight of the corruption score |
| satisfaction | weight_tax | 0.1 | share | weight of the tax score |
| satisfaction | weight_freedoms | 0.1 | share | weight of the freedoms score |
| satisfaction | kcal_need | 2200.0 | kcal per person per day | daily calorie need at which the food score is its base |
| satisfaction | food_base | 50.0 | score points | food score when supply equals the need |
| satisfaction | food_slope | 250.0 | score points per 1.0 of the supply ratio | how fast the food score rises with supply |
| satisfaction | food_ratio_cap | 1.25 | ratio of supply to need | supply above this earns nothing more |
| satisfaction | jobs_base | 100.0 | score points | jobs score at zero unemployment |
| satisfaction | jobs_slope | 3.6 | score points per percentage point of unemployment | how fast the jobs score falls with unemployment |
| satisfaction | need_base | 600.0 | USD per person per year | service need that does not depend on income |
| satisfaction | need_slope | 0.08 | USD of need per USD of income | how much service need rises with income per head |
| satisfaction | service_share | 0.14 | share of output | services spend as a share of output when the country has no spending reading |
| satisfaction | security_base | 50.0 | score points | security score at the institutions midpoint and no war |
| satisfaction | security_midpoint | 50.0 | index points | institutions value that earns the base security score |
| satisfaction | security_slope | 0.5 | score points per institutions point | how fast security rises with institutions |
| satisfaction | security_war_penalty | 45.0 | score points at full war | how much a full war costs the security score |
| satisfaction | tax_base | 105.0 | score points | tax score at zero tax burden |
| satisfaction | tax_slope | 1.9 | score points per percentage point of tax burden | how fast the tax score falls with the tax take |
| satisfaction | inflation_free | 4.0 | percent per year | inflation up to this level costs no satisfaction |
| satisfaction | inflation_penalty | 0.15 | score points per point of inflation | satisfaction lost per point of inflation above the free level |
| satisfaction | crisis_level | 40.0 | score | satisfaction below this counts as a crisis in the report |
| population | growth_max_pct | 2.6 | percent per year | natural growth at the income floor |
| population | growth_min_pct | 0.05 | percent per year | lowest natural growth the curve allows |
| population | growth_ceiling_pct | 3.2 | percent per year | highest natural growth the curve allows |
| population | income_floor_usd | 200.0 | USD per person per year | income floor under the growth curve |
| population | income_saturation_usd | 40000.0 | USD per person per year | income at which natural growth reaches its lowest |
| population | migration_rate | 0.0012 | share of population per month | scale of net migration at a one-unit pull |
| population | migration_weight_satisfaction | 0.8 | share | how much satisfaction pulls migrants |
| population | migration_weight_income | 0.2 | share | how much income per head pulls migrants |
| population | migration_neutral_satisfaction | 55.0 | score | satisfaction at which the pull is neutral |
| population | world_gdppc_usd | 12500.0 | USD per person per year | world mean income per head used as the migration reference |
| economy | tfp_max | 0.0015 | output growth per month | productivity growth at the income floor |
| economy | tfp_min | 0.0003 | output growth per month | lowest productivity growth the curve allows |
| economy | tfp_ceiling | 0.0016 | output growth per month | highest productivity growth the curve allows |
| economy | tfp_saturation_gdppc | 80000.0 | USD per person per year | income at which productivity growth reaches its lowest |
| economy | inflation_smoothing | 0.85 | share of the old value | weight kept on last month's inflation |
| economy | inflation_new_weight | 0.15 | share of the target | weight put on the computed inflation target |
| economy | inflation_base_pct | 2.0 | percent per year | inflation target with food fully supplied |
| economy | inflation_food_span | 8.0 | percentage points | extra target inflation when food supply is at its worst |
| economy | inflation_food_ratio_cap | 1.2 | ratio of supply to need | food ratio above which inflation takes no extra |
| debt | revenue_tax_add | 4.0 | percentage points of output | revenue raised beyond the tax take |
| debt | crisis_gdp_pct | 150.0 | debt as percent of output | debt above this counts as a crisis in the report |
| legitimacy | smoothing | 0.85 | share of the old value | weight kept on last month's legitimacy |
| legitimacy | new_weight | 0.15 | share of the target | weight put on the legitimacy target |
| legitimacy | satisfaction_weight | 0.65 | share of the target | how much satisfaction shapes legitimacy |
| legitimacy | freedoms_weight | 0.35 | share of the target | how much the freedoms index shapes legitimacy |
| stability | legitimacy_weight | 0.55 | share | weight of legitimacy in stability |
| stability | institutions_weight | 0.25 | share | weight of institutions in stability |
| stability | opposition_weight | 0.2 | share | weight of the absence of opposition in stability |
| stability | opposition_smoothing | 0.85 | share of the old value | weight kept on last month's opposition |
| stability | opposition_new_weight | 0.15 | share of the target | weight put on the opposition target |
| stability | opposition_base | 50.0 | score | opposition with satisfaction at its midpoint and nothing else moving it |
| stability | opposition_satisfaction_slope | 0.9 | score points per point of satisfaction above the midpoint | how fast opposition falls as satisfaction rises |
| stability | opposition_freedoms_slope | 0.35 | score points per freedoms point above the midpoint | how fast opposition rises with freedoms |
| stability | opposition_legitimacy_slope | 0.4 | score points per legitimacy point above the midpoint | how fast opposition falls as legitimacy rises |
| stability | opposition_floor | 3.0 | score | lowest opposition the curve allows |
| stability | opposition_ceiling | 95.0 | score | highest opposition the curve allows |
| stability | opposition_midpoint | 50.0 | score points | the satisfaction, freedoms and legitimacy midpoint the opposition curve turns around |
| military | - | - | - | no coefficients in code yet: the military layer is not built |
| research | - | - | - | no coefficients in code yet: the research layer is not built |

