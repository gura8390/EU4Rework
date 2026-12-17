# EU4 v1.37.5 原版奇观（Great Projects）全量审计报告

> 审计脚本：`tools/audit_great_projects.py`（只读原版 `<local-path> Universalis IV\common\great_projects`）  
> 机器可读明细：`verification/great_projects_audit.json`

## 1. 总览

- 原版 `01_monuments.txt` 收录 **138** 座奇观（纪念碑），占用 **130** 个省份；其中 8 个省份存在同省多奇观（151:hagia_sophia/sultan_ahmed_mosque, 295:kremlin/st_basil_cathedral, 183:notre_dame_cathedral/versailles, 2690:borobudur_temple/prambanan_temple, 361:pyramid_of_cheops/al_azhar_university, 112:doges_palace/venetian_arsenal_gp, 97:dutch_polders/amsterdam_bourse, 1821:porcelain_tower_nanjing/grand_canal_4）。
- 原版 `00_great_projects.txt` 收录 **3** 条运河：kiel_canal, suez_canal, panama_canal（不属于纪念碑化奇观，仅在重构时作为运河类别参考）。
- 奇观起始等级分布：T0=49，T1=65，T2=24，T3=0。
- 力量评分（只用于排序审计）：对 Tier 3 的国家/省份修正按权重求绝对值加权和；权重重点向行政效率、对异教战争分数花费、侵略扩张影响、纪律、税收、贸易、传教、稳定等倾斜，见脚本 `COUNTRY_WEIGHTS` / `PROVINCE_WEIGHTS`。它不代表精确平衡模型，但能稳定识别超模与蚊子腿两端。

## 2. 按大洲 / 超级大区 / 大区统计

### 2.1 大洲分布

| 大洲 | 奇观数量 | 占比 |
|---|---|---|
| asia | 57 | 41.3% |
| europe | 48 | 34.8% |
| africa | 12 | 8.7% |
| north_america | 11 | 8.0% |
| south_america | 7 | 5.1% |
| oceania | 2 | 1.4% |
| island_check_provinces | 1 | 0.7% |

### 2.2 超级大区分布

| Superregion | 奇观数量 |
|---|---|
| europe_superregion | 29 |
| eastern_europe_superregion | 16 |
| india_superregion | 14 |
| near_east_superregion | 12 |
| east_indies_superregion | 10 |
| china_superregion | 9 |
| central_america_superregion | 9 |
| persia_superregion | 7 |
| africa_superregion | 7 |
| andes_superregion | 5 |
| far_east_superregion | 5 |
| tartary_superregion | 5 |
| southern_africa_superregion | 3 |
| north_america_superregion | 3 |
| oceania_superregion | 2 |
| south_america_superregion | 2 |

### 2.3 奇观最密集的 20 个大区

| Region | 奇观数量 | 代表奇观 |
|---|---|---|
| italy_region | 7 | stpeters_cathedral, doges_palace, duomo_milano, malta_forts, royal_palace_caserta, santa_maria_del_fiore, venetian_arsenal_gp |
| hindusthan_region | 6 | taj_mahal, golden_temple, kashi_vishwanath, khajuraho, swayambhunath, shah_rukn_e_alam_tomb |
| mashriq_region | 5 | petra, holy_city_jerusalem, imam_hussein_al-abbas, spiral_minaret_samarra, citadel_of_aleppo |
| south_china_region | 5 | porcelain_tower_nanjing, grand_canal_1, grand_canal_2, grand_canal_3, grand_canal_4 |
| balkan_region | 4 | hagia_sophia, parthenon, rila_monasteries, sultan_ahmed_mosque |
| peru_region | 4 | machu_picchu, chan_chan_citadel, qhapaq_nam, tiwanaku |
| japan_region | 4 | himeji_castle, mount_fuji, sankin_kotai_palaces, imperial_city_kyoto |
| iberia_region | 4 | alhambra, belem_tower, el_escorial, aljaferia_palace |
| deccan_region | 4 | murud_janjira, ellora_caves, gomateshwara_statue, hampi |
| scandinavia_region | 4 | heddal_stave_church, falun_copper_mine, kronborg, visby_city |
| british_isles_region | 3 | stonehenge, tower_of_london, edinburgh_castle |
| north_china_region | 3 | forbidden_city, the_great_wall_of_china, temple_of_confucius |
| indo_china_region | 3 | angkor_wat, the_grand_palace, imperial_city_hue |
| north_german_region | 3 | cologne_cathedral, brandenburg_gate, prague |
| russia_region | 3 | kremlin, winter_palace, st_basil_cathedral |
| mexico_region | 3 | tenochtitlan, zacatecas_mine_city, tzintzuntzan |
| france_region | 3 | notre_dame_cathedral, versailles, palace_of_the_popes |
| burma_region | 3 | shwedagon_pagoda, bagan_temples, kanbawzathadi_palace |
| south_german_region | 3 | ambras_castle, ulm_minster_great_project, schonbrunn_palace |
| central_asia_region | 3 | registan_square, itchan_kala, afaq_khoja_mausoleum |

## 3. 奇观荒漠（原版 0 座奇观的大区）

93 个原版大区中有 **12** 个包含陆地省份且没有任何原版奇观；按陆地省份数（不含海区）≥15 的“大荒漠”共 **12** 个，是本次新增 28 座奇观的重点填补对象。

| Region | 陆地省份数 | 大洲 | Superregion |
|---|---|---|---|
| moluccas_region | 57 | oceania | east_indies_superregion |
| canada_region | 54 | north_america | north_america_superregion |
| australia_region | 46 | island_check_provinces | oceania_superregion |
| la_plata_region | 46 | south_america | andes_superregion |
| manchuria_region | 46 | asia | far_east_superregion |
| central_africa_region | 45 | africa | southern_africa_superregion |
| mississippi_region | 44 | north_america | north_america_superregion |
| southeast_america_region | 43 | north_america | north_america_superregion |
| great_plains_region | 40 | north_america | north_america_superregion |
| west_siberia_region | 39 | asia | tartary_superregion |
| cascadia_region | 35 | north_america | north_america_superregion |
| east_siberia_region | 27 | asia | tartary_superregion |

全部零奇观大区见 JSON `monument_deserts`；其中省数较少的小岛/边地区域不逐一列于正文。

## 4. T0 超模奇观识别

### 4.1 任务书指定重点复核的超模奇观

| 奇观 ID | 评分排名 | T3 评分 | T3 国家修正 | T3 省份修正 |
|---|---|---|---|---|
| malta_forts | 2 | 195.0 | warscore_cost_vs_other_religion=-0.15 | local_defensiveness=0.5; local_hostile_attrition=1; hostile_disembark_speed=2 |
| alhambra | 12 | 108.0 | administrative_efficiency=0.05; vassal_income=0.1; reduced_liberty_desire=10; diplomatic_reputation=1 | — |
| the_grand_palace | 16 | 90.0 | yearly_absolutism=1; governing_capacity_modifier=0.15; vassal_forcelimit_bonus=0.5; ae_impact=-0.1 | — |
| versailles | 40 | 60.0 | global_tax_modifier=0.2; improve_relation_modifier=0.15; vassal_income=0.2; nobles_loyalty_modifier=0.15; nobles_influence_modifier=0.1 | — |
| kaaba | 15 | 91.0 | prestige=0.5; religious_unity=0.2; warscore_cost_vs_other_religion=-0.1 | — |
| forbidden_city | 57 | 50.0 | yearly_absolutism=0.5; imperial_mandate=0.05; prestige_decay=-0.02 | — |

### 4.2 力量评分前 15（启发式审计排序）

| 排名 | 奇观 ID | 省份 | 大区 | 起始等级 | T3 评分 | T3 国家修正 | T3 省份修正 |
|---|---|---|---|---|---|---|---|
| 1 | falun_copper_mine | 8 Dalaskogen | scandinavia_region | 1 | 372.0 | artillery_cost=-0.2 | trade_goods_size=9 |
| 2 | malta_forts | 126 Malta | italy_region | 1 | 195.0 | warscore_cost_vs_other_religion=-0.15 | local_defensiveness=0.5; local_hostile_attrition=1; hostile_disembark_speed=2 |
| 3 | duomo_milano | 104 Milan | italy_region | 1 | 145.75 | papal_influence=2; monthly_fervor_increase=1; church_power_modifier=0.15; global_religious_conversion_resistance=0.5; church_loyalty_modifier=0.15 | local_tax_modifier=0.75 |
| 4 | cartagena_de_indias | 828 Cartagena | colombia_region | 0 | 141.0 | global_ship_trade_power=0.3; prestige_from_naval=1 | local_hostile_attrition=1; blockade_force_required=1; hostile_fleet_attrition=10 |
| 5 | salvador_da_bahia | 756 Bahia | brazil_region | 0 | 139.0 | global_trade_power=0.2; global_colonial_growth=20 | province_trade_power_value=25 |
| 6 | potosi | 795 Potosi | upper_peru_region | 0 | 135.0 | interest=-0.5 | trade_goods_size=3 |
| 7 | zacatecas_mine_city | 856 Zacatecas | mexico_region | 0 | 135.0 | interest=-0.5 | trade_goods_size=3 |
| 8 | sankore_madrasah | 1132 Timbuktu | sahel_region | 1 | 131.0 | global_institution_spread=0.5; technology_cost=-0.1; church_loyalty_modifier=0.15 | — |
| 9 | mbanza_kongo | 1170 Kongo | kongo_region | 0 | 120.0 | institution_spread_from_true_faith=0.5; reform_progress_growth=0.2; legitimacy=1; allow_free_estate_privilege_revocation=yes | — |
| 10 | winter_palace | 33 Neva | russia_region | 0 | 120.0 | yearly_absolutism=0.5; reform_progress_growth=0.2 | institution_growth=12 |
| 11 | trakai_castle | 270 Troki | baltic_region | 1 | 115.0 | prestige=1; monthly_splendor=1.5; reform_progress_growth=0.2; advisor_pool=2 | local_manpower_modifier=0.5 |
| 12 | alhambra | 223 Granada | iberia_region | 1 | 108.0 | administrative_efficiency=0.05; vassal_income=0.1; reduced_liberty_desire=10; diplomatic_reputation=1 | — |
| 13 | visby_city | 25 Gotland | scandinavia_region | 1 | 100.0 | privateer_efficiency=0.5; global_own_trade_power=0.25 | ship_recruit_speed=-0.5; hostile_disembark_speed=2 |
| 14 | prague | 266 Prague | north_german_region | 2 | 99.0 | imperial_authority_value=0.15; tolerance_own=0.5; tolerance_heretic=0.5; papal_influence=1; monthly_fervor_increase=0.5; church_power_modifier=0.1 | — |
| 15 | kaaba | 385 Mecca | arabia_region | 2 | 91.0 | prestige=0.5; religious_unity=0.2; warscore_cost_vs_other_religion=-0.1 | — |

关键超模点名：

- `malta_forts`：T1~T3 连续提供 `warscore_cost_vs_other_religion`（-5%/-10%/-15%），叠加高额本地防御、登陆速度与损耗，是所有天主教/基督教国家打异教徒时最泛用的“战争分数作弊器”；建议收敛为 -3%/-5%/-7.5%。
- `alhambra`：Tier 3 直接给 `administrative_efficiency = 5%`（行政效率是 EU4 最强乘区修正之一），还叠 `vassal_income`、`reduced_liberty_desire`、`diplomatic_reputation`；建议行政效率回调至 3%，附庸收益与自由渴望同步收敛。
- `the_grand_palace`：`yearly_absolutism = 1` + 15% 治理容量 + 50% 附庸兵力上限 + -10% AE，四重叠加；建议回调至 0.5 / 10% / 30% / -5%。
- `versailles`：税收 20%、改善关系 15%、附庸收入 20%、贵族忠诚 15% 等多重经济外交叠加；建议 T3 税收回调至 15%、附庸收入回调至 10%。
- `kaaba`：T3 `warscore_cost_vs_other_religion = -10%` 与宗教统一/威望叠加；建议回调为 -5%（T2 -2.5%）。
- `forbidden_city`：T3 `yearly_absolutism = 0.5` + `imperial_mandate = 0.05` + `prestige_decay = -0.02`；建议将 yearly_absolutism 回调至 0.25、imperial_mandate 回调至 0.03。

## 5. T3 鸡肋/弱势奇观（评分最低 40 座）

| 排名 | 奇观 ID | 省份 | 大区 | T3 评分 | T3 当前国家修正 | T3 当前省份修正 |
|---|---|---|---|---|---|---|
| 1 | citadel_of_aleppo | 377 Aleppo | mashriq_region | 0.0 | — | — |
| 2 | narikala_fortress | 423 Tblisi | caucasia_region | 0.0 | — | — |
| 3 | khajuraho | 4466 Mahoba | hindusthan_region | 4.0 | monthly_heir_claim_increase=0.3; heir_chance=0.5 | — |
| 4 | city_of_sarai | 466 Sarai | crimea_region | 6.25 | horde_unity=1; envoy_travel_time=-0.25 | — |
| 5 | sultan_ahmed_mosque | 151 Constantinople | balkan_region | 7.0 | prestige_per_development_from_conversion=0.3; tolerance_own=1 | — |
| 6 | bran_castle | 4128 Kiralyfold | carpathia_region | 7.5 | rival_border_fort_maintenance=-0.3; global_garrison_growth=0.3 | — |
| 7 | kiev_pechersk_lavra | 280 Kiev | ruthenia_region | 8.03 | yearly_patriarch_authority=0.005; tolerance_own=2 | — |
| 8 | sankin_kotai_palaces | 1028 Musashi | japan_region | 10.5 | war_taxes_cost_modifier=-1; prestige_from_land=1; general_cost=-0.1 | — |
| 9 | tower_of_london | 236 London | british_isles_region | 10.5 | army_tradition=0.5; prestige=0.5 | — |
| 10 | brandenburg_gate | 50 Berlin | north_german_region | 11.0 | monthly_militarized_society=0.05; prestige_from_land=1.5; army_tradition_from_battle=0.5; monthly_prussian_militarized_society_1=0.05; monthly_prussian_militarized_society_2=0.05; monthly_prussian_militarized_society_3=0.05 | — |
| 11 | walls_benin | 1147 Benin | guinea_region | 12.0 | prestige_from_land=1; global_prov_trade_power_modifier=0.2; nobles_loyalty_modifier=0.15 | — |
| 12 | himeji_castle | 1019 Harima | japan_region | 12.5 | prestige=0.5; spy_offence=0.15; global_spy_defence=0.25 | local_defensiveness=0.25 |
| 13 | sun_temple_konarak | 552 Cuttack | bengal_region | 12.5 | prestige_decay=-0.01; religious_unity=0.25 | — |
| 14 | divrigi_hospital_mosque | 4310 Divrigi | anatolia_region | 12.65 | monthly_piety_accelerator=0.001; innovativeness_gain=0.33; reinforce_speed=0.25 | — |
| 15 | kazan_kremlin | 1082 Kazan | ural_region | 13.75 | great_project_upgrade_time=-0.25; global_autonomy=-0.05; garrison_damage=1 | — |
| 16 | khami_ruins | 1184 Zimbabwe | south_africa_region | 14.0 | technology_cost=-0.05; fabricate_claims_cost=-0.3 | — |
| 17 | churches_lalibela | 2769 Lasta | horn_of_africa_region | 14.5 | global_missionary_strength=0.02; missionary_maintenance_cost=-0.1; prestige=1 | — |
| 18 | chichen_itza | 846 Yucatan | central_america_region | 15.0 | manpower_recovery_speed=0.2; global_regiment_recruit_speed=-0.5; infantry_cost=-0.1 | — |
| 19 | ellora_caves | 545 Marathwada | deccan_region | 16.0 | tolerance_own=1; tolerance_heretic=1; tolerance_heathen=1; brahmins_hindu_loyalty_modifier=0.15 | — |
| 20 | shwedagon_pagoda | 4399 Dagon | burma_region | 16.5 | yearly_karma_decay=0.1; church_loyalty_modifier=0.15 | local_development_cost=-0.1 |
| 21 | maidan-e_naqsh-e_jahan | 429 Isfahan | persia_region | 17.0 | legitimacy=1; monthly_splendor=1.5; prestige_per_development_from_conversion=0.3 | — |
| 22 | ulm_minster_great_project | 1872 Ulm | south_german_region | 17.0 | free_city_imperial_authority=0.2; prestige=1; tolerance_own=1; church_loyalty_modifier=0.15 | — |
| 23 | dutch_polders | 97 Holland | low_countries_region | 18.0 | global_trade_goods_size_modifier=0.1; burghers_loyalty_modifier=0.15 | — |
| 24 | mausoleum_at_halicarnassus | 319 Mentese | anatolia_region | 18.0 | prestige=1; monthly_splendor=1.5; monarch_lifespan=0.1 | — |
| 25 | etchimiadzin_cathedral | 419 Yerevan | caucasia_region | 19.0 | tolerance_own=2; global_missionary_strength=0.02; prestige_per_development_from_conversion=0.3 | — |
| 26 | heddal_stave_church | 4144 Bratsberg | scandinavia_region | 19.0 | stability_cost_modifier=-0.1; missionary_maintenance_cost=-0.2; missionaries=1 | — |
| 27 | ait_benhaddou | 4568 Demnate | maghreb_region | 19.65 | caravan_power=0.33; trade_efficiency=0.1; global_trade_power=0.05 | — |
| 28 | jokhang_temple | 677 Lhasa | tibet_region | 19.75 | religious_unity=0.25; global_missionary_strength=0.02; missionary_maintenance_cost=-0.3; yearly_karma_decay=0.05 | — |
| 29 | chola_temples | 2026 Tanjore | coromandel_region | 20.0 | global_missionary_strength=0.02; culture_conversion_cost=-0.1; brahmins_hindu_loyalty_modifier=0.15 | — |
| 30 | dujiangyan | 679 Chengdu | xinan_region | 20.0 | global_monthly_devastation=-0.05 | — |
| 31 | swayambhunath | 557 Katmandu | hindusthan_region | 20.5 | yearly_karma_decay=0.1; church_loyalty_modifier=0.15; brahmins_hindu_loyalty_modifier=0.15; global_heretic_missionary_strength=0.02 | — |
| 32 | bagan_temples | 2399 Pagan | burma_region | 20.75 | yearly_karma_decay=0.15; global_missionary_strength=0.02; missionaries=2 | — |
| 33 | great_mosque_djenne | 1134 Jenne | niger_region | 21.0 | monthly_piety_accelerator=0.003; global_heathen_missionary_strength=0.03; missionaries=1 | — |
| 34 | imam_hussein_al-abbas | 409 Hillah | mashriq_region | 21.0 | monthly_piety_accelerator=0.003; global_heretic_missionary_strength=0.03; church_loyalty_modifier=0.15 | — |
| 35 | imperial_city_hue | 2373 Hue | indo_china_region | 21.5 | yearly_harmony=0.5; yearly_karma_decay=0.15; legitimacy=1; state_maintenance_modifier=-0.25; min_autonomy_in_territories=-0.1 | — |
| 36 | city_of_sanaa | 390 Sanaa | arabia_region | 21.65 | mercantilism_cost=-0.33; merchants=1 | — |
| 37 | amsterdam_bourse | 97 Holland | low_countries_region | 22.0 | trade_company_investment_cost=-0.1 | trade_value_modifier=0.2 |
| 38 | baiturrahman_grand_mosque | 617 Lamuri | malaya_region | 22.0 | global_missionary_strength=0.02; tolerance_own=2; church_loyalty_modifier=0.15 | — |
| 39 | bam_citadel | 2220 Bam | persia_region | 22.0 | caravan_power=0.4; merchants=1 | — |
| 40 | stpeters_cathedral | 118 Roma | italy_region | 22.0 | appoint_cardinal_cost=-0.2; curia_powers_cost=-0.1; idea_cost=-0.1; church_influence_modifier=0.1 | — |

其中 `narikala_fortress`、`citadel_of_aleppo` 的 Tier 2 / Tier 3 国家与省份修正均为空（升级到 T3 几乎零收益）；另有一批奇观只给 0.1 左右传教强度、1~2 点外交声誉或微小本地数值，无法形成 T3 应对得起 5000 金币/480 月升级成本的国家级收益。

## 6. 文化/宗教硬锁观察

共有 **30** 座原版奇观在 `build_trigger`/`can_use_modifiers_trigger`/`can_upgrade_trigger` 中出现文化或文化组条件。典型单文化/窄文化锁：

| 奇观 ID | 文化条件 | 触发摘要 |
|---|---|---|
| moai | polynesian | culture = polynesian province_is_or_accepts_culture = yes culture = polynesian province_is_or_accepts_culture = yes culture = polynesian province_is_or_accepts_culture = yes |
| gyeongbok_palace | korean, korean_new | OR = { AND = { OR = { culture = korean_new culture = korean } province_is_or_accepts_culture = yes OR = { province_is_or_accepts_religion = { religion = confucianism } has_owner_harmonized_religion = yes } } owner = { custom_trigger_tooltip = { tooltip = enable_korean_palace_tt has_country_flag = enable_korean_palace_flag } } } OR = { AND = { OR =  |
| golestan_palace | persian |  AND = { culture = persian province_is_or_accepts_culture = yes } AND = { culture = persian province_is_or_accepts_culture = yes } |
| amsterdam_bourse | dutch | OR = { culture = dutch owner = { accepted_culture = dutch } } OR = { culture = dutch owner = { accepted_culture = dutch } } OR = { culture = dutch owner = { accepted_culture = dutch } } |

再平衡重点放宽 `amsterdam_bourse`（荷兰文化硬锁 → 日耳曼文化组）、`golestan_palace`（波斯单一文化 → 伊朗文化组）、`moai`（波利尼西亚单一文化 → 波利尼西亚文化组），其余宗教/文化组条件保留其历史语境。

## 7. 全量奇观清单（138 座）

| 奇观 ID | 省份 | 大区 | 大洲 | 起始 | T1 | T2 | T3 | T3 国家修正摘要 |
|---|---|---|---|---|---|---|---|---|
| afaq_khoja_mausoleum | 739 Kashgar | central_asia_region | asia | 0 | 13.0 | 19.2 | 29.0 | monthly_piety_accelerator=0.003; religious_unity=0.5; church_loyalty_modifier=0.15 |
| ait_benhaddou | 4568 Demnate | maghreb_region | africa | 2 | 0.5 | 7.0 | 19.65 | caravan_power=0.33; trade_efficiency=0.1; global_trade_power=0.05 |
| al_azhar_university | 361 Cairo | egypt_region | africa | 1 | 43.75 | 37.5 | 65.0 | advisor_pool=2; idea_cost=-0.05; yearly_government_power=1 |
| alhambra | 223 Granada | iberia_region | europe | 1 | 23.0 | 33.0 | 108.0 | administrative_efficiency=0.05; vassal_income=0.1; reduced_liberty_desire=10; diplomatic_reputation=1 |
| aljaferia_palace | 214 Aragon | iberia_region | europe | 1 | 9.0 | 36.5 | 64.5 | harsh_treatment_cost=-0.33; global_missionary_strength=0.02; global_religious_conversion_resistance=0.5 |
| ambras_castle | 73 Tirol | south_german_region | europe | 0 | 11.1 | 18.0 | 25.5 | prestige=0.5; drill_gain_modifier=0.5 |
| amsterdam_bourse | 97 Holland | low_countries_region | europe | 0 | 9.0 | 14.0 | 22.0 | trade_company_investment_cost=-0.1 |
| angkor_wat | 609 Angkor | indo_china_region | asia | 1 | 12.75 | 25.5 | 25.75 | yearly_karma_decay=0.15; technology_cost=-0.1 |
| bagan_temples | 2399 Pagan | burma_region | asia | 2 | 4.25 | 10.5 | 20.75 | yearly_karma_decay=0.15; global_missionary_strength=0.02; missionaries=2 |
| baiturrahman_grand_mosque | 617 Lamuri | malaya_region | asia | 0 | 14.0 | 12.0 | 22.0 | global_missionary_strength=0.02; tolerance_own=2; church_loyalty_modifier=0.15 |
| bam_citadel | 2220 Bam | persia_region | asia | 2 | 5.0 | 21.0 | 22.0 | caravan_power=0.4; merchants=1 |
| bara_katra | 564 Dakha | bengal_region | asia | 0 | 14.5 | 17.0 | 63.75 | trade_steering=0.2; global_ship_trade_power=0.3; merchants=1; burghers_loyalty_modifier=0.15; jains_loyalty_modifier=0.15 |
| belem_tower | 227 Lisboa | iberia_region | europe | 0 | 21.0 | 47.0 | 75.5 | global_trade_power=0.15; global_sailors_modifier=0.25 |
| borobudur_temple | 2690 Pajang | indonesia_region | asia | 0 | 3.0 | 14.0 | 50.5 | culture_conversion_cost=-0.25; global_unrest=-2; num_accepted_cultures=1; global_autonomy=-0.05 |
| bran_castle | 4128 Kiralyfold | carpathia_region | europe | 1 | 8.0 | 5.0 | 7.5 | rival_border_fort_maintenance=-0.3; global_garrison_growth=0.3 |
| brandenburg_gate | 50 Berlin | north_german_region | europe | 0 | 2.7 | 6.65 | 11.0 | monthly_militarized_society=0.05; prestige_from_land=1.5; army_tradition_from_battle=0.5; monthly_prussian_militarized_society_1=0.05; monthly_prussian_militarized_society_2=0.05;  |
| buda_castle | 153 Pest | carpathia_region | europe | 0 | 20.0 | 40.25 | 70.5 | global_institution_spread=0.3; embracement_cost=-0.1; idea_cost=-0.05 |
| buddha_statues | 2225 Bamyan | khorasan_region | asia | 1 | 10.0 | 16.0 | 35.0 | culture_conversion_cost=-0.25; global_missionary_strength=0.01; missionaries=1; idea_cost=-0.05 |
| cahokia | 917 Cahokia | great_lakes_region | north_america | 2 | 25.05 | 65.1 | 30.15 | tribal_development_growth=0.03; global_manpower_modifier=0.2 |
| cartagena_de_indias | 828 Cartagena | colombia_region | south_america | 0 | 21.5 | 81.5 | 141.0 | global_ship_trade_power=0.3; prestige_from_naval=1 |
| chan_chan_citadel | 812 Chanchan | peru_region | south_america | 2 | 23.45 | 52.8 | 67.25 | diplomatic_upkeep=2; yearly_authority=0.3; monthly_divine_authority=0.15 |
| chichen_itza | 846 Yucatan | central_america_region | north_america | 1 | 6.5 | 10.5 | 15.0 | manpower_recovery_speed=0.2; global_regiment_recruit_speed=-0.5; infantry_cost=-0.1 |
| chola_temples | 2026 Tanjore | coromandel_region | asia | 2 | 4.0 | 11.0 | 20.0 | global_missionary_strength=0.02; culture_conversion_cost=-0.1; brahmins_hindu_loyalty_modifier=0.15 |
| churches_lalibela | 2769 Lasta | horn_of_africa_region | africa | 2 | 3.5 | 7.25 | 14.5 | global_missionary_strength=0.02; missionary_maintenance_cost=-0.1; prestige=1 |
| citadel_of_aleppo | 377 Aleppo | mashriq_region | asia | 1 | 0.0 | 0.0 | 0.0 | — |
| city_of_sanaa | 390 Sanaa | arabia_region | asia | 2 | 6.5 | 10.0 | 21.65 | mercantilism_cost=-0.33; merchants=1 |
| city_of_sarai | 466 Sarai | crimea_region | europe | 2 | 3.25 | 3.25 | 6.25 | horde_unity=1; envoy_travel_time=-0.25 |
| cologne_cathedral | 85 Koln | north_german_region | europe | 1 | 22.25 | 50.5 | 79.35 | papal_influence=2; monthly_fervor_increase=1; church_power_modifier=0.15; enforce_religion_cost=-0.33 |
| divrigi_hospital_mosque | 4310 Divrigi | anatolia_region | europe | 1 | 4.0 | 6.0 | 12.65 | monthly_piety_accelerator=0.001; innovativeness_gain=0.33; reinforce_speed=0.25 |
| doges_palace | 112 Venezia | italy_region | europe | 1 | 20.5 | 41.4 | 62.75 | reform_progress_growth=0.3; republican_tradition=0.5; monthly_authority_power=-0.05 |
| dujiangyan | 679 Chengdu | xinan_region | asia | 1 | 12.25 | 5.5 | 20.0 | global_monthly_devastation=-0.05 |
| duomo_milano | 104 Milan | italy_region | europe | 1 | 44.25 | 88.5 | 145.75 | papal_influence=2; monthly_fervor_increase=1; church_power_modifier=0.15; global_religious_conversion_resistance=0.5; church_loyalty_modifier=0.15 |
| dutch_polders | 97 Holland | low_countries_region | europe | 1 | 8.0 | 10.0 | 18.0 | global_trade_goods_size_modifier=0.1; burghers_loyalty_modifier=0.15 |
| edinburgh_castle | 248 Lothian | british_isles_region | europe | 1 | 5.0 | 14.0 | 31.0 | nobles_loyalty_modifier=0.15; free_mil_policy=1 |
| el_escorial | 217 Madrid | iberia_region | europe | 0 | 2.0 | 12.25 | 24.5 | global_autonomy=-0.05; governing_capacity_modifier=0.1; global_tariffs=0.2; treasure_fleet_income=0.2 |
| ellora_caves | 545 Marathwada | deccan_region | asia | 1 | 4.5 | 9.0 | 16.0 | tolerance_own=1; tolerance_heretic=1; tolerance_heathen=1; brahmins_hindu_loyalty_modifier=0.15 |
| erdene_zuu | 4678 East Qaraqorum | mongolia_region | asia | 0 | 11.05 | 24.62 | 38.25 | horde_unity=1; religious_unity=0.3; church_loyalty_modifier=0.15; yearly_karma_decay=0.05 |
| etchimiadzin_cathedral | 419 Yerevan | caucasia_region | asia | 1 | 5.0 | 10.0 | 19.0 | tolerance_own=2; global_missionary_strength=0.02; prestige_per_development_from_conversion=0.3 |
| falun_copper_mine | 8 Dalaskogen | scandinavia_region | europe | 1 | 120.0 | 246.0 | 372.0 | artillery_cost=-0.2 |
| fire_temple_of_ateshgah | 421 Shirvan | caucasia_region | asia | 1 | 15.25 | 33.5 | 66.75 | discipline=0.1; fire_damage_received=-0.1; fire_damage=0.05; culture_conversion_cost=-0.1 |
| forbidden_city | 1816 Beijing | north_china_region | asia | 1 | 25.0 | 37.5 | 50.0 | yearly_absolutism=0.5; imperial_mandate=0.05; prestige_decay=-0.02 |
| fuerte_del_morro | 492 Puerto Rico | carribeans_region | north_america | 0 | 13.0 | 22.0 | 35.5 | naval_forcelimit_modifier=0.3; overlord_naval_forcelimit_modifier=0.3 |
| golden_kremnica | 154 Hont | carpathia_region | europe | 1 | 2.25 | 18.25 | 34.55 | monthly_gold_inflation_modifier=-0.33; gold_depletion_chance_modifier=-0.33; interest=-1 |
| golden_temple | 2075 Doaba | hindusthan_region | asia | 0 | 13.75 | 19.5 | 33.0 | global_autonomy=-0.1; min_autonomy_in_territories=-0.15 |
| golestan_palace | 428 Teheran | persia_region | asia | 0 | 6.15 | 16.25 | 32.5 | diplomatic_reputation=2; monthly_persian_influence=0.1; monthly_splendor=2 |
| gomateshwara_statue | 4421 Seringapatam | deccan_region | asia | 1 | 26.5 | 23.0 | 46.0 | tolerance_own=1; tolerance_heretic=1; tolerance_heathen=1; tolerance_of_heretics_capacity=1; tolerance_of_heathens_capacity=1; diplomatic_reputation=2 |
| grand_canal_1 | 684 Hangzhou | south_china_region | asia | 1 | 26.0 | 49.0 | 57.0 | eunuchs_loyalty_modifier=0.05 |
| grand_canal_2 | 1822 Suzhou | south_china_region | asia | 1 | 26.0 | 49.0 | 57.0 | eunuchs_loyalty_modifier=0.05 |
| grand_canal_3 | 2145 Zhenjiang | south_china_region | asia | 1 | 26.0 | 49.0 | 57.0 | eunuchs_loyalty_modifier=0.05 |
| grand_canal_4 | 1821 Nanjing | south_china_region | asia | 1 | 26.0 | 49.0 | 57.0 | eunuchs_loyalty_modifier=0.05 |
| great_mosque_djenne | 1134 Jenne | niger_region | africa | 1 | 5.0 | 16.0 | 21.0 | monthly_piety_accelerator=0.003; global_heathen_missionary_strength=0.03; missionaries=1 |
| gyeongbok_palace | 735 Hanseong | korea_region | asia | 2 | 16.25 | 40.5 | 76.0 | advisor_cost=-0.2; monarch_admin_power=2; global_autonomy=-0.1 |
| hagia_sophia | 151 Constantinople | balkan_region | europe | 2 | 3.75 | 12.51 | 23.02 | tolerance_own=1; tolerance_heretic=1; monthly_piety_accelerator=0.002; yearly_patriarch_authority=0.005; papal_influence=1; church_loyalty_modifier=0.15 |
| hampi | 541 Vijayanagar | deccan_region | asia | 1 | 13.0 | 28.0 | 38.5 | prestige=1; religious_unity=0.25; all_estate_loyalty_equilibrium=0.15 |
| harar_jugol | 1211 Harer | horn_of_africa_region | africa | 1 | 16.0 | 14.0 | 33.0 | stability_cost_modifier=-0.25; prestige_per_development_from_conversion=0.3 |
| heddal_stave_church | 4144 Bratsberg | scandinavia_region | europe | 0 | 13.0 | 12.5 | 19.0 | stability_cost_modifier=-0.1; missionary_maintenance_cost=-0.2; missionaries=1 |
| himeji_castle | 1019 Harima | japan_region | asia | 1 | 7.5 | 12.0 | 12.5 | prestige=0.5; spy_offence=0.15; global_spy_defence=0.25 |
| holy_city_jerusalem | 379 Jerusalem | mashriq_region | asia | 2 | 12.85 | 26.0 | 52.75 | prestige=0.5; global_heretic_missionary_strength=0.03; missionaries=1; monthly_fervor_increase=1; church_power_modifier=0.15; papal_influence=1 |
| holy_city_kairouan | 4566 Kairwan | maghreb_region | africa | 2 | 31.0 | 53.5 | 82.0 | monthly_piety_accelerator=0.003; tolerance_own=1; institution_spread_from_true_faith=0.5 |
| imam_hussein_al-abbas | 409 Hillah | mashriq_region | asia | 1 | 7.0 | 14.0 | 21.0 | monthly_piety_accelerator=0.003; global_heretic_missionary_strength=0.03; church_loyalty_modifier=0.15 |
| imperial_city_hue | 2373 Hue | indo_china_region | asia | 0 | 4.25 | 14.15 | 21.5 | yearly_harmony=0.5; yearly_karma_decay=0.15; legitimacy=1; state_maintenance_modifier=-0.25; min_autonomy_in_territories=-0.1 |
| imperial_city_kyoto | 1020 Yamashiro | japan_region | asia | 1 | 16.25 | 40.0 | 80.0 | all_estate_loyalty_equilibrium=0.1; reduced_liberty_desire=10; max_absolutism=10; legitimacy=1 |
| inukshuk | 1006 Chipewyan | hudson_bay_region | north_america | 1 | 12.0 | 12.75 | 25.75 | num_accepted_cultures=2; same_culture_advisor_cost=-0.2; promote_culture_cost=-0.15 |
| itchan_kala | 441 Khiva | central_asia_region | asia | 1 | 40.0 | 62.0 | 80.0 | placed_merchant_power_modifier=1; center_of_trade_upgrade_cost=-0.2; reduced_trade_penalty_on_non_main_tradenode=0.25 |
| jokhang_temple | 677 Lhasa | tibet_region | asia | 1 | 2.55 | 9.12 | 19.75 | religious_unity=0.25; global_missionary_strength=0.02; missionary_maintenance_cost=-0.3; yearly_karma_decay=0.05 |
| kaaba | 385 Mecca | arabia_region | asia | 2 | 4.6 | 47.5 | 91.0 | prestige=0.5; religious_unity=0.2; warscore_cost_vs_other_religion=-0.1 |
| kanbawzathadi_palace | 586 Pegu | burma_region | asia | 0 | 10.5 | 16.0 | 50.0 | diplomatic_reputation=1; diplomatic_upkeep=2; advisor_cost=-0.2 |
| kashi_vishwanath | 2095 Varanasi | hindusthan_region | asia | 1 | 12.0 | 31.5 | 51.0 | core_creation=-0.1; ae_impact=-0.1; brahmins_hindu_loyalty_modifier=0.15 |
| kazan_kremlin | 1082 Kazan | ural_region | europe | 0 | 6.75 | 9.75 | 13.75 | great_project_upgrade_time=-0.25; global_autonomy=-0.05; garrison_damage=1 |
| khajuraho | 4466 Mahoba | hindusthan_region | asia | 1 | 10.5 | 2.65 | 4.0 | monthly_heir_claim_increase=0.3; heir_chance=0.5 |
| khami_ruins | 1184 Zimbabwe | south_africa_region | africa | 1 | 0.5 | 13.5 | 14.0 | technology_cost=-0.05; fabricate_claims_cost=-0.3 |
| kiev_pechersk_lavra | 280 Kiev | ruthenia_region | europe | 1 | 0.01 | 4.01 | 8.03 | yearly_patriarch_authority=0.005; tolerance_own=2 |
| kilwa_city | 1196 Kilwa | east_africa_region | africa | 2 | 13.5 | 37.0 | 62.0 | prestige=1; global_ship_trade_power=0.3; placed_merchant_power=4 |
| krakow_cloth_hall | 262 Krakow | poland_region | europe | 1 | 26.0 | 26.0 | 52.0 | merchants=2; global_trade_power=0.1 |
| kremlin | 295 Moskva | russia_region | europe | 1 | 14.5 | 27.5 | 64.9 | global_regiment_cost=-0.1 |
| kronborg | 12 Sjaelland | scandinavia_region | europe | 1 | 12.0 | 26.5 | 47.9 | naval_tradition_from_trade=1 |
| machu_picchu | 807 Huamanga | peru_region | south_america | 1 | 10.0 | 40.0 | 50.75 | idea_cost=-0.15; reform_progress_growth=0.1; mercantilism_cost=-0.15 |
| maidan-e_naqsh-e_jahan | 429 Isfahan | persia_region | asia | 0 | 5.25 | 10.5 | 17.0 | legitimacy=1; monthly_splendor=1.5; prestige_per_development_from_conversion=0.3 |
| malbork_castle | 1841 Marienburg | baltic_region | europe | 2 | 18.25 | 36.0 | 41.75 | legitimacy=1; devotion=1; mercenary_cost=-0.1; garrison_size=0.25 |
| malta_forts | 126 Malta | italy_region | europe | 1 | 49.5 | 117.5 | 195.0 | warscore_cost_vs_other_religion=-0.15 |
| mausoleum_at_halicarnassus | 319 Mentese | anatolia_region | europe | 0 | 4.5 | 10.5 | 18.0 | prestige=1; monthly_splendor=1.5; monarch_lifespan=0.1 |
| mbanza_kongo | 1170 Kongo | kongo_region | africa | 0 | 50.0 | 82.0 | 120.0 | institution_spread_from_true_faith=0.5; reform_progress_growth=0.2; legitimacy=1; allow_free_estate_privilege_revocation=yes |
| mehrangarh_fort | 514 Marwar | west_india_region | asia | 0 | 12.0 | 18.0 | 36.5 | prestige=1; advisor_cost=-0.2; special_unit_forcelimit=0.1 |
| mesa_verde | 875 Canyon | california_region | north_america | 1 | 22.5 | 42.5 | 75.0 | idea_cost=-0.1; technology_cost=-0.1 |
| moai | 1988 Rapa Nui | oceanea_region | oceania | 1 | 6.0 | 12.0 | 23.0 | religious_unity=0.25; tolerance_own=1; tolerance_heretic=1; nobles_loyalty_modifier=0.15 |
| mount_fuji | 1029 Kai | japan_region | asia | 1 | 15.0 | 32.0 | 49.5 | yearly_karma_decay=0.1; prestige=0.5 |
| murud_janjira | 2089 Chaul | deccan_region | asia | 0 | 8.5 | 21.75 | 35.5 | naval_forcelimit_modifier=0.3; naval_maintenance_modifier=-0.2; navy_tradition=1; admiral_cost=-0.1 |
| nan_madoll | 1995 Micronesia | oceanea_region | oceania | 1 | 20.0 | 35.0 | 65.0 | global_colonial_growth=25; navy_tradition=1; colonist_placement_chance=0.05 |
| narikala_fortress | 423 Tblisi | caucasia_region | europe | 1 | 117.5 | 0.0 | 0.0 | — |
| nizwa_fort | 403 Nizwa | arabia_region | asia | 0 | 10.75 | 16.25 | 36.25 | autonomy_change_time=-0.25; all_estate_possible_privileges=1; max_absolutism=10 |
| notre_dame_cathedral | 183 Ile-de-France | france_region | europe | 2 | 12.25 | 24.5 | 51.75 | papal_influence=2; monthly_fervor_increase=1; church_power_modifier=0.15; tolerance_own=2; religious_unity=0.1 |
| palace_of_the_popes | 202 Avignon | france_region | europe | 1 | 5.0 | 29.25 | 45.25 | church_privilege_slots=1; church_loyalty_modifier=0.15; papal_influence=2; church_power_modifier=0.33; monthly_fervor_increase=0.5 |
| parthenon | 146 Athens | balkan_region | europe | 0 | 15.0 | 35.0 | 50.5 | advisor_cost=-0.2; advisor_pool=1; yearly_corruption=-0.1 |
| petra | 2327 Maan | mashriq_region | asia | 0 | 11.0 | 11.75 | 27.65 | diplomatic_reputation=2; envoy_travel_time=-0.33; diplomatic_upkeep=1; fabricate_claims_cost=-0.2 |
| porcelain_tower_nanjing | 1821 Nanjing | south_china_region | asia | 2 | 30.5 | 41.75 | 63.25 | meritocracy=0.5; global_institution_spread=0.3; embracement_cost=-0.15 |
| potosi | 795 Potosi | upper_peru_region | south_america | 0 | 40.0 | 87.5 | 135.0 | interest=-0.5 |
| prague | 266 Prague | north_german_region | europe | 2 | 26.75 | 62.0 | 99.0 | imperial_authority_value=0.15; tolerance_own=0.5; tolerance_heretic=0.5; papal_influence=1; monthly_fervor_increase=0.5; church_power_modifier=0.1 |
| prambanan_temple | 2690 Pajang | indonesia_region | asia | 0 | 4.4 | 10.0 | 26.0 | development_cost=-0.1; global_missionary_strength=0.02; missionaries=1 |
| pura_besakih | 631 Bali | indonesia_region | asia | 2 | 8.0 | 16.1 | 32.25 | brahmins_hindu_loyalty_modifier=0.15; stability_cost_modifier=-0.15; war_exhaustion=-0.05; global_unrest=-1 |
| pyramid_of_cheops | 361 Cairo | egypt_region | africa | 0 | 16.25 | 17.5 | 25.0 | yearly_government_power=1; all_estate_loyalty_equilibrium=0.05; prestige_decay=-0.01; no_stability_loss_on_monarch_death=yes |
| qhapaq_nam | 820 Quito | peru_region | south_america | 1 | 10.75 | 21.5 | 39.45 | yearly_authority=0.3; monthly_divine_authority=0.15; reinforce_speed=0.33; trade_efficiency=0.2 |
| registan_square | 454 Samarkand | central_asia_region | asia | 1 | 19.0 | 32.0 | 51.0 | monthly_piety_accelerator=0.003; stability_cost_modifier=-0.25; enforce_religion_cost=-0.15 |
| rila_monasteries | 4703 Kostendil | balkan_region | europe | 1 | 18.0 | 32.0 | 52.0 | stability_cost_modifier=-0.3; religious_unity=0.25; church_loyalty_modifier=0.15 |
| royal_palace_caserta | 121 Napoli | italy_region | europe | 0 | 11.5 | 38.0 | 66.0 | prestige=1; reform_progress_growth=0.15; governing_capacity=100 |
| salvador_da_bahia | 756 Bahia | brazil_region | south_america | 0 | 62.0 | 93.0 | 139.0 | global_trade_power=0.2; global_colonial_growth=20 |
| san_antonio_missions | 4627 Tanu | rio_grande_region | north_america | 0 | 33.0 | 46.0 | 75.0 | global_heathen_missionary_strength=0.03; institution_spread_from_true_faith=0.3; missionaries=1 |
| sankin_kotai_palaces | 1028 Musashi | japan_region | asia | 0 | 5.0 | 8.0 | 10.5 | war_taxes_cost_modifier=-1; prestige_from_land=1; general_cost=-0.1 |
| sankore_madrasah | 1132 Timbuktu | sahel_region | africa | 1 | 32.0 | 76.5 | 131.0 | global_institution_spread=0.5; technology_cost=-0.1; church_loyalty_modifier=0.15 |
| santa_maria_del_fiore | 116 Firenze | italy_region | europe | 2 | 4.25 | 23.5 | 44.5 | advisor_cost=-0.2; monthly_splendor=2; prestige_decay=-0.01 |
| schonbrunn_palace | 134 Wien | south_german_region | europe | 0 | 5.0 | 11.25 | 42.5 | monthly_splendor=2; chance_to_inherit=0.1; diplomats=1; years_to_integrate_personal_union=-5 |
| shah_rukn_e_alam_tomb | 506 Multan | hindusthan_region | asia | 1 | 14.0 | 24.0 | 28.0 | tolerance_own=2; relation_with_heretics=20 |
| shwedagon_pagoda | 4399 Dagon | burma_region | asia | 1 | 12.0 | 29.25 | 16.5 | yearly_karma_decay=0.1; church_loyalty_modifier=0.15 |
| spiral_minaret_samarra | 2310 Tikrit | mashriq_region | asia | 0 | 7.5 | 15.0 | 24.0 | global_missionary_strength=0.03; prestige=1; church_loyalty_modifier=0.15 |
| st_basil_cathedral | 295 Moskva | russia_region | europe | 0 | 8.0 | 16.0 | 24.0 | same_religion_advisor_cost=-0.2; tolerance_own=2; all_estate_loyalty_equilibrium=0.1 |
| stonehenge | 234 Hampshire | british_isles_region | europe | 0 | 3.0 | 15.0 | 40.0 | tolerance_heretic=1; tolerance_heathen=1; stability_cost_modifier=-0.25; global_missionary_strength=0.01 |
| stpeters_cathedral | 118 Roma | italy_region | europe | 0 | 0.5 | 11.0 | 22.0 | appoint_cardinal_cost=-0.2; curia_powers_cost=-0.1; idea_cost=-0.1; church_influence_modifier=0.1 |
| sultan_ahmed_mosque | 151 Constantinople | balkan_region | europe | 0 | 10.0 | 16.0 | 7.0 | prestige_per_development_from_conversion=0.3; tolerance_own=1 |
| sun_temple_konarak | 552 Cuttack | bengal_region | asia | 2 | 4.0 | 7.25 | 12.5 | prestige_decay=-0.01; religious_unity=0.25 |
| swayambhunath | 557 Katmandu | hindusthan_region | asia | 1 | 24.0 | 52.25 | 20.5 | yearly_karma_decay=0.1; church_loyalty_modifier=0.15; brahmins_hindu_loyalty_modifier=0.15; global_heretic_missionary_strength=0.02 |
| taj_mahal | 524 Central Doab | hindusthan_region | asia | 0 | 12.25 | 29.25 | 22.5 | monthly_piety_accelerator=0.003; prestige_decay=-0.01; monthly_splendor=2; power_projection_from_insults=1 |
| temple_of_confucius | 2140 Yanzhou | north_china_region | asia | 1 | 2.75 | 14.65 | 28.5 | yearly_harmony=0.5; religious_unity=0.5; prestige=1 |
| tenochtitlan | 852 Mexico | mexico_region | island_check_provinces | 2 | 25.5 | 46.8 | 72.0 | yearly_doom_reduction=2 |
| the_grand_palace | 4831 Bangkok | indo_china_region | asia | 0 | 17.5 | 36.5 | 90.0 | yearly_absolutism=1; governing_capacity_modifier=0.15; vassal_forcelimit_bonus=0.5; ae_impact=-0.1 |
| the_great_wall_of_china | 698 Ningxia | north_china_region | asia | 1 | 13.2 | 32.15 | 51.25 | hostile_attrition=2; garrison_size=0.25 |
| tikal | 842 Peten | central_america_region | north_america | 0 | 27.0 | 44.0 | 52.0 | stability_cost_modifier=-0.3; global_unrest=-2 |
| tiwanaku | 2831 Tiahuanaco | peru_region | south_america | 0 | 2.75 | 11.5 | 22.25 | yearly_authority=0.3; monthly_divine_authority=0.15; global_missionary_strength=0.02; religious_unity=0.3 |
| tortuga_island | 489 Tortuga | carribeans_region | north_america | 0 | 22.0 | 30.8 | 51.5 | privateer_efficiency=0.5; power_projection_from_insults=1; capture_ship_chance=0.3 |
| tower_of_london | 236 London | british_isles_region | europe | 1 | 11.25 | 5.25 | 10.5 | army_tradition=0.5; prestige=0.5 |
| trakai_castle | 270 Troki | baltic_region | europe | 1 | 20.5 | 59.0 | 115.0 | prestige=1; monthly_splendor=1.5; reform_progress_growth=0.2; advisor_pool=2 |
| tzintzuntzan | 2624 Patzcuaro | mexico_region | north_america | 1 | 16.0 | 22.5 | 39.25 | blood_gain_modifier=0.25; diplomatic_reputation=2; culture_conversion_time=-0.3; ignore_coring_distance=yes |
| ulm_minster_great_project | 1872 Ulm | south_german_region | europe | 1 | 3.5 | 9.5 | 17.0 | free_city_imperial_authority=0.2; prestige=1; tolerance_own=1; church_loyalty_modifier=0.15 |
| venetian_arsenal_gp | 112 Venezia | italy_region | europe | 1 | 16.0 | 60.0 | 61.25 | allowed_galleass_fraction=0.25; has_galleass=yes |
| versailles | 183 Ile-de-France | france_region | europe | 0 | 22.25 | 40.0 | 60.0 | global_tax_modifier=0.2; improve_relation_modifier=0.15; vassal_income=0.2; nobles_loyalty_modifier=0.15; nobles_influence_modifier=0.1 |
| visby_city | 25 Gotland | scandinavia_region | europe | 1 | 27.0 | 61.0 | 100.0 | privateer_efficiency=0.5; global_own_trade_power=0.25 |
| walls_benin | 1147 Benin | guinea_region | africa | 2 | 9.0 | 9.5 | 12.0 | prestige_from_land=1; global_prov_trade_power_modifier=0.2; nobles_loyalty_modifier=0.15 |
| white_house | 953 Conoy | northeast_america_region | north_america | 0 | 18.0 | 40.0 | 68.0 | reform_progress_growth=0.2; state_governing_cost=-0.25; reelection_cost=-0.1 |
| winter_palace | 33 Neva | russia_region | europe | 0 | 45.0 | 80.0 | 120.0 | yearly_absolutism=0.5; reform_progress_growth=0.2 |
| zacatecas_mine_city | 856 Zacatecas | mexico_region | north_america | 0 | 40.0 | 87.5 | 135.0 | interest=-0.5 |

## 8. 审计结论与后续改造方向

- 超模端集中在 `malta_forts` / `alhambra` / `the_grand_palace` / `versailles` / `kaaba` / `forbidden_city`，通过 `tools/rebalance_monuments.py` 做收敛。
- 弱势端选 25+ 座（本实施实际加强 39 座）补入国家级战略收益，重点让 T2/T3 具备清晰定位：海权、圣战、行政、科研、传教、贸易、驻防各有代表。
- 奇观荒漠中，波兰-立陶宛/东欧、北欧、德意志中欧、中亚丝路、撒哈拉以南非洲、东南亚/东亚、美洲将新增 28 座高历史考据奇观，全部使用未占用的真实省份与已存在的 `.dds` 贴图。

