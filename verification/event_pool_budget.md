# EU4 Rework：阶段一事件池预算与冷却治理报告

> 数据来源：`verification/vanilla_full_audit.json`（原版 v1.37.5 全量事件审计）  
> 统计口径：`expected_per_century = (weight / pool_total) × (100 / 间隔年数)`，为 trigger 每次满足时的理论上限，用于排序与预算，不代表必然触发。

## 1. 总览

| 指标 | 数值 |
|---|---:|
| 周期 random_events 候选（无 fire_only_once 且无 flag 门槛） | 1225 |
| 周期 events 直发候选 | 2 |
| 通用/随机/理念/阶层/海陆军池候选（generic pool） | 737 |
| 已治理：审计第 4.2 节 Top 30 | 30 |
| 已治理：第二批高频通用事件 | 16 |
| 已治理候选合计（去重） | 46 |
| 尚未处理候选 | 1179 |
| 其中通用池尚未处理 | 713 |

治理原则：**只对高频、高权重、高重复度事件加独立冷却，不一次性重写全部 1,225 个周期候选**，保留原版事件库的整体节奏与历史事件触发结构。

## 2. 冷却治理批次

### 2.1 Top 30（第一批，`er_cd_` 冷却）

| 文件 | 事件 | 冷却天数 |
|---|---|---:|
| `PersianInfluence.txt` | `promoting_art_events.3` | 1825 |
| `PersianInfluence.txt` | `promoting_art_events.4` | 1825 |
| `PersianInfluence.txt` | `promoting_art_events.5` | 1825 |
| `PersianInfluence.txt` | `promoting_art_events.6` | 1825 |
| `PersianInfluence.txt` | `promoting_art_events.7` | 1825 |
| `flavorDAN.txt` | `kalmar_union_events.7` | 3650 |
| `flavorDAN.txt` | `kalmar_union_events.8` | 3650 |
| `ChineseFactions.txt` | `china_events.57` | 3650 |
| `ChineseFactions.txt` | `china_events.47` | 2920 |
| `ChineseFactions.txt` | `china_events.51` | 2920 |
| `ChineseFactions.txt` | `china_events.54` | 2920 |
| `ChineseFactions.txt` | `china_events.58` | 2920 |
| `ChineseFactions.txt` | `china_events.60` | 2920 |
| `CorruptionEvents.txt` | `corruption_event.11` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.12` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.13` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.14` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.15` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.1` | 3650 |
| `EstatePrivilegesAndAgendasEvents.txt` | `estate_privileges_and_agendas_events.4` | 3650 |
| `EstatePrivilegesAndAgendasEvents.txt` | `estate_privileges_and_agendas_events.5` | 3650 |
| `FlavorGBR.txt` | `flavor_gbr.103` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.104` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.105` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.106` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.107` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.108` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.109` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.110` | 2920 |
| `FlavorGBR.txt` | `flavor_gbr.111` | 2920 |

### 2.2 第二批：剩余高频通用事件（`eu4r_cd_` 冷却）

第二批 = Top 30 之外、通用池中 `expected_per_century ≥ 1.0` 的全部候选：

| 文件 | 事件 | 冷却天数 |
|---|---|---:|
| `CorruptionEvents.txt` | `corruption_event.2` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.3` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.4` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.5` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.6` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.7` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.8` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.9` | 3650 |
| `CorruptionEvents.txt` | `corruption_event.10` | 3650 |
| `estate_led_regencies.txt` | `estate_regency_events.2` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.3` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.4` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.5` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.6` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.7` | 1825 |
| `estate_led_regencies.txt` | `estate_regency_events.9` | 1825 |

## 3. 期望频率分布（治理前 vs 治理后）

| 期望区间（次/世纪） | 已治理候选 | 未处理候选 |
|---|---:|---:|
| ≥ 2.0 | 39 | 10 |
| 1.0 – 2.0 | 7 | 27 |
| 0.5 – 1.0 | 0 | 92 |
| 0.25 – 0.5 | 0 | 464 |
| < 0.25 | 0 | 586 |

- 已治理候选的期望频率理论上限合计：**170.8 次/世纪**；未处理候选合计：**331.71 次/世纪**。
- 说明：加冷却后，最高频事件的单池触发频率已被压到“冷却期决定的上限”；本表“未处理候选”仅统计尚未加冷却的事件，不表示它们全部高频。

## 4. 剩余高频通用候选（按池/文件）

### 4.1 剩余候选按 on_action 池

| on_action | 剩余通用候选数 |
|---|---:|
| `on_five_year_pulse` | 292 |
| `on_five_year_pulse_2` | 128 |
| `on_four_year_pulse_4` | 97 |
| `on_bi_yearly_pulse_4` | 85 |
| `on_bi_yearly_pulse` | 71 |
| `on_thri_yearly_pulse_3` | 30 |
| `on_four_year_pulse` | 10 |

### 4.2 剩余候选按文件（前 20）

| 文件 | 剩余通用候选数 |
|---|---:|
| `ideagroups.txt` | 292 |
| `RandomEvents.txt` | 167 |
| `SubjectInteractionEvents.txt` | 30 |
| `CultureandReligionEvents.txt` | 19 |
| `Trade.txt` | 16 |
| `estate_burghers.txt` | 15 |
| `estate_church.txt` | 15 |
| `Innovativeness.txt` | 15 |
| `estate_janissaries.txt` | 12 |
| `estate_brahmins.txt` | 10 |
| `estate_cossacks.txt` | 10 |
| `estate_jains.txt` | 10 |
| `estate_nobles.txt` | 10 |
| `estate_rajput.txt` | 10 |
| `estate_vaisyas.txt` | 10 |
| `ArmyProfessionalism.txt` | 10 |
| `estate_tribes.txt` | 10 |
| `PirateEvents.txt` | 10 |
| `estate_dhimmi.txt` | 8 |
| `estate_marathas.txt` | 8 |

### 4.3 剩余通用候选中期望频率最高的 25 个

| 期望/世纪 | on_action | 文件 | 事件 | 权重/池 | 选项数 | 标题 |
|---:|---|---|---|---:|---:|---|
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.1` | 50/3000 | 2 | Pretender [Root.Monarch.GetTitle] Rises |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.11` | 50/3000 | 2 | Soldiers March on their Stomachs |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.14` | 50/3000 | 2 | Embargoes and Smugglers |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.15` | 50/3000 | 2 | Our Vassal's Smugglers |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.17` | 50/3000 | 1 | War Never Changes |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.18` | 50/3000 | 1 | Benefits of Scutage |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.19` | 50/3000 | 2 | Chaotic Conscripts |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.20` | 50/3000 | 2 | Squandering Loyalists |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.21` | 50/3000 | 2 | The Loyalist Embarrassment |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.22` | 50/3000 | 1 | Successful Loyalists |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.23` | 50/3000 | 2 | Loyalists cause a Rebellion |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.24` | 50/3000 | 1 | The Cruel Behavior of Uncouth Officers |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.25` | 50/3000 | 1 | A Gentleman and an Officer |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.26` | 50/3000 | 1 | The more we sell, the more we sow, the more we grow |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.27` | 50/3000 | 1 | Exacerbation of Export Effects |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.29` | 50/3000 | 2 | Legitimacy Questioned |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.30` | 50/3000 | 2 | The Hole Called Bankruptcy |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.31` | 50/3000 | 3 | The Question of Rights |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.32` | 50/3000 | 2 | Subject Turns Against You |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.34` | 50/3000 | 2 | Loyal Subjects |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.35` | 50/3000 | 2 | Disloyal Subjects |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.36` | 50/3000 | 2 | Cannon Fodder |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.38` | 50/3000 | 2 | An Extra Tax |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.4` | 50/3000 | 2 | Incompetent Cousin in [incompetent_cousin_country.GetName] |
| 0.56 | `on_thri_yearly_pulse_3` | `SubjectInteractionEvents.txt` | `subject_interaction_events.40` | 50/3000 | 2 | Rightful Ownership |

## 5. 后续批次建议

1. **第三批**：`SubjectInteractionEvents` 等每世纪约 0.56 次的中频事件，可按条约互动状态分组补 5 年冷却。
2. **第四批**：`ideagroups` / `RandomEvents` 中 0.25–0.5 次区间的理念组/通用随机事件，按“理念组开启后一次性/十年冷却”处理。
3. **低频尾部（< 0.25 次/世纪）**：保留原版 MTTH 节奏，不批量加冷却；仅对纯通知、零效果事件做人工合并评估。
4. 任何后续批次仍需遵守：不碰历史灾害/内战/宗教战争事件；只改事件层，不覆盖 `on_actions` 权重池结构。

## 6. 池结构原始摘要

| on_action | 间隔(年) | random 成员 | events 直发成员 | 审计候选 | 其中通用池 | 已治理 | 未处理 |
|---|---:|---:|---:|---:|---:|---:|---:|
| `on_yearly_pulse` | 1 | 0 | 1 | 0 | 0 | 0 | 0 |
| `on_bi_yearly_pulse` | 2 | 180 | 2 | 151 | 71 | 0 | 151 |
| `on_bi_yearly_pulse_2` | 2 | 15 | 0 | 15 | 15 | 15 | 0 |
| `on_bi_yearly_pulse_3` | 2 | 6 | 2 | 5 | 0 | 5 | 0 |
| `on_bi_yearly_pulse_4` | 2 | 133 | 0 | 124 | 87 | 2 | 122 |
| `on_bi_yearly_pulse_5` | 2 | 94 | 0 | 83 | 0 | 0 | 83 |
| `on_thri_yearly_pulse` | 3 | 101 | 0 | 81 | 0 | 0 | 81 |
| `on_thri_yearly_pulse_2` | 3 | 22 | 0 | 20 | 0 | 0 | 20 |
| `on_thri_yearly_pulse_3` | 3 | 50 | 0 | 47 | 30 | 0 | 47 |
| `on_thri_yearly_pulse_4` | 3 | 15 | 0 | 15 | 0 | 6 | 9 |
| `on_four_year_pulse` | 4 | 206 | 0 | 131 | 10 | 0 | 131 |
| `on_four_year_pulse_2` | 4 | 9 | 0 | 9 | 0 | 9 | 0 |
| `on_four_year_pulse_3` | 4 | 10 | 0 | 10 | 0 | 0 | 10 |
| `on_four_year_pulse_4` | 4 | 101 | 0 | 98 | 97 | 0 | 98 |
| `on_five_year_pulse` | 5 | 296 | 1 | 292 | 292 | 0 | 292 |
| `on_five_year_pulse_2` | 5 | 136 | 0 | 128 | 128 | 0 | 128 |
| `on_five_year_pulse_3` | 5 | 16 | 0 | 14 | 7 | 7 | 7 |
| `on_five_year_pulse_4` | 5 | 3 | 0 | 2 | 0 | 2 | 0 |

机器可读明细见 `verification/event_pool_budget.json`。
