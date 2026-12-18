-- EU4 Rework - Curia native panel tests (Harmony fake game).
-- Every capability the extension calls is answered here; the answers model
-- the Curia rework's own variables, flags and hidden events. Event effects in
-- the real game reach the state a frame or two later, which on_frame's serial
-- polling handles; tests advance frames the same way.

local TAGS = require("tags")
local ID = {}
for i, tag in ipairs(TAGS) do
  ID[tag] = i
end

local function decision(key, can, reasons)
  local d = {
    decision = key,
    name = key,
    major = false,
    can = can,
  }
  if reasons and #reasons > 0 then
    d.reasons = reasons
  end
  return d
end

local function drop_decision(S, key)
  for i = #S.decisions, 1, -1 do
    if S.decisions[i].decision == key then
      table.remove(S.decisions, i)
    end
  end
end

local function new_state()
  return {
    player = "CAS",
    date = { year = 1444, month = 11, day = 11 },
    decisions = {
      decision("eu4r_check_curia_score", true),
      decision("eu4r_seize_papal_regency", false, { "必须在战争中直接占领罗马" }),
      decision("eu4r_manage_curia_treasury", true),
    },
    vars = {
      CAS = {
        eu4r_score_cardinals = 15,
        eu4r_score_italy_cap = 0,
        eu4r_score_italy_prov = 0,
        eu4r_score_neighbor = 10,
        eu4r_score_subject = 0,
        eu4r_score_hre_ally = 20,
        eu4r_score_diplo_piety = 55,
        eu4r_papal_score_total = 100,
        eu4r_ui_treasury_tier = 3,
        eu4r_ui_refresh_serial = 0,
        eu4r_ui_frontrunner_id = ID.FRA,
        eu4r_ui_controller_id = ID.CAS,
      },
      FRA = { eu4r_papal_score_total = 120 },
      GEN = { eu4r_papal_score_total = 80 },
      PAP = { eu4r_papal_leader_score = 120 },
    },
    flags = {
      CAS = { eu4r_curia_candidate = true, actual_papal_controller = true },
      FRA = { eu4r_curia_candidate = true, eu4r_curia_frontrunner = true },
      GEN = { eu4r_curia_candidate = true },
      PAP = {},
    },
    opinions = {
      { country = "FRA", opinion = 0, aggressive_expansion = 0 },
      { country = "GEN", opinion = 0, aggressive_expansion = 0 },
      { country = "PAP", opinion = 0, aggressive_expansion = 0 },
    },
    tier = 3,
    fired = {},
    taken = {},
  }
end

local function advance(mod, frames)
  for _ = 1, frames do
    mod:frame()
  end
end

local function open_with(S)
  local mod = open()
  mod:answer("session.get", function()
    return { number = 1, player = S.player, observing = false, date = S.date }
  end)
  mod:answer("decision.list", function()
    return S.decisions
  end)
  mod:answer("country.opinions", function()
    return S.opinions
  end)
  mod:answer("script.flag", function(req)
    local tag = req.scope and req.scope.country or ""
    local value = S.flags[tag] and S.flags[tag][req.name]
    if value == nil or value == false then
      return { set = false }
    end
    if type(value) == "table" then
      return value
    end
    return { set = true }
  end)
  mod:answer("script.variable", function(req)
    local tag = req.scope and req.scope.country or ""
    local value = S.vars[tag] and S.vars[tag][req.name]
    if value == nil then
      return { set = false, value = 0 }
    end
    return { set = true, value = value }
  end)
  mod:answer("script.set_variable", function(req)
    local tag = req.scope and req.scope.country or ""
    S.vars[tag] = S.vars[tag] or {}
    S.vars[tag][req.name] = req.value
  end)
  mod:answer("script.fire_event", function(req)
    local tag = req.scope and req.scope.country or ""
    S.fired[#S.fired + 1] = req.id
    if req.id == "eu4r_papacy.90" then
      if S.refresh_fail then
        return nil, "not_ready", "尚未就绪"
      end
      local vars = S.vars[tag]
      if not vars then
        return
      end
      local frontrunner_score = S.vars.FRA.eu4r_papal_score_total or 0
      S.vars.PAP = S.vars.PAP or {}
      S.vars.PAP.eu4r_papal_leader_score = frontrunner_score
      vars.eu4r_ui_treasury_tier = S.tier
      vars.eu4r_ui_refresh_serial = (vars.eu4r_ui_refresh_serial or 0) + 1
      local front_id, controller_id = 0, 0
      for tag, flags in pairs(S.flags) do
        if flags.eu4r_curia_frontrunner then
          front_id = ID[tag] or 0
        end
        if flags.actual_papal_controller then
          controller_id = ID[tag] or 0
        end
      end
      vars.eu4r_ui_frontrunner_id = front_id
      vars.eu4r_ui_controller_id = controller_id
      return
    end
    if req.id == "eu4r_papacy.30" or req.id == "eu4r_papacy.31" or req.id == "eu4r_papacy.32" or req.id == "eu4r_papacy.33" then
      if S.action_fail_id == req.id then
        return nil, "rejected", "事件触发条件不满足"
      end
      S.flags[tag] = S.flags[tag] or {}
      S.flags[tag].eu4r_curia_treasury_cd = { set = true, day = S.date }
      drop_decision(S, "eu4r_manage_curia_treasury")
      S.tier = 0
      return
    end
    return nil, "not_found", "没有事件 " .. tostring(req.id)
  end)
  mod:answer("decision.take", function(req)
    S.taken[#S.taken + 1] = req.decision
    if req.decision == "eu4r_seize_papal_regency" then
      S.flags.FRA.actual_papal_controller = nil
      S.flags.CAS.actual_papal_controller = true
      return
    end
    return nil, "rejected", "条件不满足"
  end)
  mod:session()
  return mod
end

local function open_panel(S)
  local mod = open_with(S)
  mod:entry("curia")
  advance(mod, 2)
  return mod
end

test("a country outside the Curia does not get the entry button", function()
  local S = new_state()
  S.decisions = { decision("some_other_decision", true) }
  local mod = open_with(S)
  local ok = pcall(function()
    mod:entry("curia")
  end)
  assert(not ok, "the entry button must stay hidden for a non-Catholic country")
  assert(mod:window("curia").open == false)
end)

test("opening the panel shows controller, frontrunner, scores, rank and treasury", function()
  local S = new_state()
  local mod = open_panel(S)
  local w = mod:window("curia")
  assert(w.open, "the panel must open")
  assert(w.controller.text == "卡斯蒂利亚", w.controller.text)
  assert(w.frontrunner.text:find("法兰西", 1, true) and w.frontrunner.text:find("120", 1, true), w.frontrunner.text)
  assert(w.own.text:find("100", 1, true) and w.own.text:find("+20", 1, true), w.own.text)
  assert(w.rank.text == "符合参选条件", w.rank.text)
  assert(w.score_1.text:find("15", 1, true), w.score_1.text)
  assert(w.score_7.text:find("55", 1, true), w.score_7.text)
  assert(w.total.text == "100", w.total.text)
  assert(w.treasury_line.text == "教廷金库：达到 500", w.treasury_line.text)
  assert(w.cooldown_line.text == "调度冷却：已就绪", w.cooldown_line.text)
  assert(w.treasury.enabled == true, "treasury must be available as controller")
  assert(w.seize.enabled == false, "seize must be disabled until its conditions hold")
  assert(w.message.text == "可刷新评估，或选择教廷金库调度、武力摄政圣座。", w.message.text)
end)

test("refreshing waits for the event's serial and updates the numbers", function()
  local S = new_state()
  local mod = open_panel(S)
  S.vars.CAS.eu4r_papal_score_total = 130
  S.vars.FRA.eu4r_papal_score_total = 140
  S.tier = 2
  mod:press("curia", "refresh")
  local w = mod:window("curia")
  assert(w.message.text:find("正在刷新", 1, true), w.message.text)
  assert(w.own.text:find("100", 1, true), "the old value must still be shown before the refresh lands")
  advance(mod, 2)
  w = mod:window("curia")
  assert(w.own.text:find("130", 1, true), w.own.text)
  assert(w.message.text:find("评估已刷新", 1, true), w.message.text)
  assert(w.message.text:find("140", 1, true), w.message.text)
  assert(w.treasury_line.text == "教廷金库：400–499", w.treasury_line.text)
end)

test("a failed refresh is reported without stopping the panel", function()
  local S = new_state()
  local mod = open_panel(S)
  S.refresh_fail = true
  mod:press("curia", "refresh")
  local w = mod:window("curia")
  assert(w.message.text:find("刷新评估失败", 1, true), w.message.text)
  assert(w.open == true)
  assert(#mod:errors() == 0, mod:errors()[1])
end)

test("treasury options follow the funds tier and execute through the hidden event", function()
  local S = new_state()
  S.tier = 2
  local mod = open_panel(S)
  mod:press("curia", "treasury")
  advance(mod, 1)
  local tw = mod:window("treasury")
  assert(tw.open, "the treasury window must open")
  assert(tw.state.text:find("400–499", 1, true), tw.state.text)
  assert(tw.do_crusade.enabled == false, "500 is not affordable at 400-499")
  assert(tw.do_cathedral.enabled == true, "400 is affordable at 400-499")
  assert(tw.do_envoy.enabled == true, "300 is affordable at 400-499")
  assert(tw.do_embezzle.enabled == false, "500 is not affordable at 400-499")

  mod:press("treasury", "do_cathedral")
  advance(mod, 3)
  assert(S.fired[2] == "eu4r_papacy.31", tostring(S.fired[2]))
  assert(S.fired[3] == "eu4r_papacy.90", tostring(S.fired[3]))
  assert(mod:window("treasury").open == false, "the treasury window closes after dispatch")
  local w = mod:window("curia")
  assert(w.message.text:find("已拨款 400", 1, true), w.message.text)
  assert(w.treasury.enabled == false, "the cooldown disables the treasury button")
  assert(w.cooldown_line.text:find("调度冷却：上次调度", 1, true), w.cooldown_line.text)
end)

test("seizing the papacy asks for confirmation before taking the decision", function()
  local S = new_state()
  S.flags.CAS.actual_papal_controller = nil
  S.flags.FRA.actual_papal_controller = true
  S.decisions[2] = decision("eu4r_seize_papal_regency", true)
  local mod = open_panel(S)
  local w = mod:window("curia")
  assert(w.seize.enabled == true, "seize must be available once its conditions hold")

  mod:press("curia", "seize")
  local popups = mod:popups()
  assert(#popups == 1, "one confirmation popup")
  assert(popups[1].title == "武力摄政圣座", popups[1].title)
  assert(#popups[1].buttons == 2, "cancel and confirm")
  assert(#S.taken == 0, "nothing is taken before confirmation")

  mod:answer_popup(popups[1].popup, 2)
  advance(mod, 3)
  assert(S.taken[1] == "eu4r_seize_papal_regency", tostring(S.taken[1]))
  assert(#S.taken == 1, "the decision is taken once")
  w = mod:window("curia")
  assert(w.message.text:find("已武力摄政圣座", 1, true), w.message.text)
  assert(w.controller.text == "卡斯蒂利亚", w.controller.text)
end)

test("cancelling the confirmation leaves the Curia untouched", function()
  local S = new_state()
  S.decisions[2] = decision("eu4r_seize_papal_regency", true)
  local mod = open_panel(S)
  mod:press("curia", "seize")
  local popups = mod:popups()
  mod:answer_popup(popups[1].popup, 1)
  mod:frame()
  assert(#S.taken == 0, "cancel must not take the decision")
  assert(mod:window("curia").open == true)
end)
