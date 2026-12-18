# EU4 Rework：自定义事件频率与稳定度奖励审计

> 生成工具：`tools/audit_custom_event_balance.py`  
> 范围：`source/events/event_rework_*.txt`（EventRework 合并内容）与 `source/events/eu4r_*.txt`（EU4 Rework 原生内容）。

## 1. 汇总

| 分组 | 事件数 | 选项数 | 含正稳定选项的事件 | 全部选项都给正稳定 | 正稳定选项数 | MTTH 事件 | fire_only_once | 冷却事件 | MTTH 最小–最大（月） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 全部自定义事件 | 667 | 1979 | 118 | 0 | 118 | 541 | 336 | 540 | 2–1320 |
| EventRework 全部 | 604 | 1812 | 102 | 0 | 102 | 496 | 336 | 496 | 60–1320 |
| EventRework 随机池 | 160 | 480 | 51 | 0 | 51 | 160 | 0 | 160 | 960–1320 |
| EventRework 国别 | 444 | 1332 | 51 | 0 | 51 | 336 | 336 | 336 | 60–330 |
| EU4 Rework 原生（eu4r_*） | 63 | 167 | 16 | 0 | 16 | 45 | 0 | 44 | 2–600 |

## 2. 关键发现

- EventRework 国别事件：444 个事件，336 个为 MTTH 触发（其中 336 个 fire_only_once），MTTH 最短 60 个月、最长 330 个月；336 个带冷却 flag。
- EventRework 随机池：160 个事件，全部带冷却，MTTH 960–1320 个月；其中 51 个事件至少一个选项给正稳定。
- EU4 Rework 原生事件：63 个事件，16 个至少一个选项给正稳定；其中含并行加入的共和/议会风味事件。
- 全部自定义事件中，118 / 667 个事件至少有一个 +稳定选项；0 个事件所有选项都给 +稳定。

## 3. EventRework 国别事件 MTTH 最低的 40 个

| MTTH(月) | 文件 | 事件 | 选项数 | 正稳定选项数 |
|---:|---|---|---:|---:|
| 60 | `event_rework_ara.txt` | `event_rework_ara.12` | 3 | 0 |
| 60 | `event_rework_ara.txt` | `event_rework_ara.7` | 3 | 0 |
| 60 | `event_rework_ayu.txt` | `event_rework_ayu.10` | 3 | 1 |
| 60 | `event_rework_ayu.txt` | `event_rework_ayu.8` | 3 | 0 |
| 60 | `event_rework_dan.txt` | `event_rework_dan.11` | 3 | 0 |
| 60 | `event_rework_dan.txt` | `event_rework_dan.12` | 3 | 0 |
| 60 | `event_rework_dan.txt` | `event_rework_dan.9` | 3 | 0 |
| 60 | `event_rework_kor.txt` | `event_rework_kor.12` | 3 | 0 |
| 60 | `event_rework_kor.txt` | `event_rework_kor.5` | 3 | 0 |
| 60 | `event_rework_mam.txt` | `event_rework_mam.12` | 3 | 0 |
| 60 | `event_rework_mos.txt` | `event_rework_mos.12` | 3 | 0 |
| 60 | `event_rework_per.txt` | `event_rework_per.1` | 3 | 0 |
| 60 | `event_rework_por.txt` | `event_rework_por.10` | 3 | 1 |
| 60 | `event_rework_por.txt` | `event_rework_por.12` | 3 | 0 |
| 60 | `event_rework_qng.txt` | `event_rework_qng.4` | 3 | 0 |
| 60 | `event_rework_swe.txt` | `event_rework_swe.2` | 3 | 0 |
| 60 | `event_rework_swe.txt` | `event_rework_swe.9` | 3 | 0 |
| 60 | `event_rework_tur.txt` | `event_rework_tur.10` | 3 | 0 |
| 60 | `event_rework_tur.txt` | `event_rework_tur.8` | 3 | 0 |
| 60 | `event_rework_ven.txt` | `event_rework_ven.12` | 3 | 1 |
| 75 | `event_rework_lan.txt` | `event_rework_lan.3` | 3 | 0 |
| 75 | `event_rework_lan.txt` | `event_rework_lan.7` | 3 | 0 |
| 75 | `event_rework_ned.txt` | `event_rework_ned.6` | 3 | 0 |
| 90 | `event_rework_ara.txt` | `event_rework_ara.10` | 3 | 0 |
| 90 | `event_rework_ayu.txt` | `event_rework_ayu.7` | 3 | 0 |
| 90 | `event_rework_boh.txt` | `event_rework_boh.12` | 3 | 0 |
| 90 | `event_rework_bur.txt` | `event_rework_bur.12` | 3 | 0 |
| 90 | `event_rework_bur.txt` | `event_rework_bur.2` | 3 | 0 |
| 90 | `event_rework_byz.txt` | `event_rework_byz.1` | 3 | 1 |
| 90 | `event_rework_byz.txt` | `event_rework_byz.12` | 3 | 0 |
| 90 | `event_rework_dai.txt` | `event_rework_dai.1` | 3 | 0 |
| 90 | `event_rework_dai.txt` | `event_rework_dai.12` | 3 | 0 |
| 90 | `event_rework_dai.txt` | `event_rework_dai.3` | 3 | 0 |
| 90 | `event_rework_dan.txt` | `event_rework_dan.10` | 3 | 0 |
| 90 | `event_rework_dan.txt` | `event_rework_dan.5` | 3 | 0 |
| 90 | `event_rework_eng.txt` | `event_rework_eng.13` | 3 | 0 |
| 90 | `event_rework_eng.txt` | `event_rework_eng.16` | 3 | 0 |
| 90 | `event_rework_eth.txt` | `event_rework_eth.1` | 3 | 0 |
| 90 | `event_rework_eth.txt` | `event_rework_eth.12` | 3 | 0 |
| 90 | `event_rework_eth.txt` | `event_rework_eth.3` | 3 | 0 |

## 4. 稳定度选项最多的 EventRework 国别事件（前 20）

| 文件 | 事件 | MTTH(月) | 选项数 | 正稳定选项数 |
|---|---|---:|---:|---:|
| `event_rework_ara.txt` | `event_rework_ara.8` | None | 3 | 1 |
| `event_rework_ayu.txt` | `event_rework_ayu.10` | 60 | 3 | 1 |
| `event_rework_ayu.txt` | `event_rework_ayu.11` | None | 3 | 1 |
| `event_rework_bra.txt` | `event_rework_bra.1` | 120 | 3 | 1 |
| `event_rework_bra.txt` | `event_rework_bra.11` | 180 | 3 | 1 |
| `event_rework_bra.txt` | `event_rework_bra.2` | None | 3 | 1 |
| `event_rework_bur.txt` | `event_rework_bur.10` | 150 | 3 | 1 |
| `event_rework_byz.txt` | `event_rework_byz.1` | 90 | 3 | 1 |
| `event_rework_byz.txt` | `event_rework_byz.10` | 150 | 3 | 1 |
| `event_rework_cas.txt` | `event_rework_cas.11` | 150 | 3 | 1 |
| `event_rework_cas.txt` | `event_rework_cas.7` | None | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.10` | 120 | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.11` | None | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.4` | 120 | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.5` | 120 | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.6` | None | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.7` | 120 | 3 | 1 |
| `event_rework_dai.txt` | `event_rework_dai.9` | 135 | 3 | 1 |
| `event_rework_eng.txt` | `event_rework_eng.1` | 240 | 3 | 1 |
| `event_rework_eng.txt` | `event_rework_eng.14` | None | 3 | 1 |

## 5. 稳定度选项最多的 EU4 Rework 原生事件（前 20）

| 文件 | 事件 | MTTH(月) | 选项数 | 正稳定选项数 |
|---|---|---:|---:|---:|
| `eu4r_election_flavor.txt` | `eu4r_elec.13` | 600 | 3 | 1 |
| `eu4r_election_flavor.txt` | `eu4r_elec.15` | 600 | 3 | 1 |
| `eu4r_election_flavor.txt` | `eu4r_elec.6` | 600 | 3 | 1 |
| `eu4r_election_flavor.txt` | `eu4r_elec.9` | 600 | 3 | 1 |
| `eu4r_modernization_events.txt` | `eu4r_modernization.10` | None | 2 | 1 |
| `eu4r_modernization_events.txt` | `eu4r_modernization.6` | None | 2 | 1 |
| `eu4r_modernization_events.txt` | `eu4r_modernization.7` | None | 2 | 1 |
| `eu4r_modernization_events.txt` | `eu4r_modernization.8` | None | 2 | 1 |
| `eu4r_modernization_events.txt` | `eu4r_modernization.9` | None | 2 | 1 |
| `eu4r_parliament_flavor.txt` | `eu4r_parl_ev.12` | 600 | 3 | 1 |
| `eu4r_parliament_flavor.txt` | `eu4r_parl_ev.13` | 600 | 3 | 1 |
| `eu4r_parliament_flavor.txt` | `eu4r_parl_ev.4` | 600 | 3 | 1 |
| `eu4r_republic_events.txt` | `eu4r_rep.2` | 120 | 2 | 1 |
| `eu4r_republic_flavor.txt` | `eu4r_rep_ev.1` | 600 | 3 | 1 |
| `eu4r_republic_flavor.txt` | `eu4r_rep_ev.3` | 600 | 3 | 1 |
| `eu4r_republic_flavor.txt` | `eu4r_rep_ev.4` | 600 | 3 | 1 |
| `eu4r_election_flavor.txt` | `eu4r_elec.1` | 600 | 3 | 0 |
| `eu4r_election_flavor.txt` | `eu4r_elec.10` | 600 | 3 | 0 |
| `eu4r_election_flavor.txt` | `eu4r_elec.11` | 600 | 3 | 0 |
| `eu4r_election_flavor.txt` | `eu4r_elec.12` | 600 | 3 | 0 |

## 6. 按文件汇总（仅列出含正稳定选项的事件）

| 文件 | 事件数 | MTTH 事件 | 冷却事件 | 含正稳定选项事件 | 正稳定选项数 |
|---|---:|---:|---:|---:|---:|
| `eu4r_election_flavor.txt` | 15 | 15 | 15 | 4 | 4 |
| `eu4r_modernization_events.txt` | 10 | 0 | 0 | 5 | 5 |
| `eu4r_parliament_flavor.txt` | 15 | 15 | 15 | 3 | 3 |
| `eu4r_republic_events.txt` | 7 | 5 | 4 | 1 | 1 |
| `eu4r_republic_flavor.txt` | 10 | 10 | 10 | 3 | 3 |
| `event_rework_ara.txt` | 12 | 10 | 10 | 1 | 1 |
| `event_rework_ayu.txt` | 12 | 10 | 10 | 2 | 2 |
| `event_rework_bra.txt` | 12 | 10 | 10 | 3 | 3 |
| `event_rework_bur.txt` | 12 | 9 | 9 | 1 | 1 |
| `event_rework_byz.txt` | 12 | 10 | 10 | 2 | 2 |
| `event_rework_cas.txt` | 12 | 10 | 10 | 2 | 2 |
| `event_rework_dai.txt` | 12 | 8 | 8 | 7 | 7 |
| `event_rework_eng.txt` | 18 | 12 | 12 | 4 | 4 |
| `event_rework_eth.txt` | 12 | 10 | 10 | 2 | 2 |
| `event_rework_fra.txt` | 18 | 11 | 11 | 2 | 2 |
| `event_rework_hab.txt` | 18 | 12 | 12 | 4 | 4 |
| `event_rework_lan.txt` | 12 | 10 | 10 | 4 | 4 |
| `event_rework_mng.txt` | 18 | 12 | 12 | 1 | 1 |
| `event_rework_mos.txt` | 18 | 11 | 11 | 1 | 1 |
| `event_rework_nap.txt` | 12 | 10 | 10 | 3 | 3 |
| `event_rework_ned.txt` | 12 | 10 | 10 | 1 | 1 |
| `event_rework_pap.txt` | 12 | 10 | 10 | 3 | 3 |
| `event_rework_pol.txt` | 12 | 9 | 9 | 2 | 2 |
| `event_rework_por.txt` | 12 | 9 | 9 | 1 | 1 |
| `event_rework_qng.txt` | 12 | 10 | 10 | 2 | 2 |
| `event_rework_rand_east_asia.txt` | 40 | 40 | 40 | 18 | 18 |
| `event_rework_rand_europe.txt` | 40 | 40 | 40 | 6 | 6 |
| `event_rework_rand_global.txt` | 40 | 40 | 40 | 16 | 16 |
| `event_rework_rand_islamic.txt` | 40 | 40 | 40 | 11 | 11 |
| `event_rework_tim.txt` | 12 | 9 | 9 | 1 | 1 |
| `event_rework_tur.txt` | 18 | 11 | 11 | 1 | 1 |
| `event_rework_ven.txt` | 12 | 10 | 10 | 1 | 1 |

> 说明：MTTH 为基础月数，未计入 trigger 条件、修正因子与冷却；统计用于定位奖励与频率问题，不等同于游戏内实际触发次数。
