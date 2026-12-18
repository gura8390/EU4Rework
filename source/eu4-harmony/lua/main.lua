-- EU4 Rework - Curia native panel (Harmony 0.3 extension).
--
-- The panel mirrors the Curia rework's own rules:
--   * it only reads the score variables the mod's scripted effects maintain;
--   * "刷新评估" fires the hidden event eu4r_papacy.90, which runs
--     eu4r_refresh_curia_scores_effect, stores the UI helper variables and
--     bumps eu4r_ui_refresh_serial; the panel waits for that serial before
--     reading, because an event's effects reach the game a frame later;
--   * "调度教廷金库" fires the hidden events eu4r_papacy.30..33, which reuse
--     the same scripted effects as eu4r_papacy.20 (one source of truth);
--   * "武力摄政圣座" takes the existing decision eu4r_seize_papal_regency.
-- No capability outside the catalogue is used, and no save data is needed:
-- all durable state lives in the mod's own flags, variables and events.

local SCORES = {
  "eu4r_score_cardinals",
  "eu4r_score_italy_cap",
  "eu4r_score_italy_prov",
  "eu4r_score_neighbor",
  "eu4r_score_subject",
  "eu4r_score_hre_ally",
  "eu4r_score_diplo_piety",
}

local EVENTS = {
  refresh = "eu4r_papacy.90",
  crusade = "eu4r_papacy.30",
  cathedral = "eu4r_papacy.31",
  envoy = "eu4r_papacy.32",
  embezzle = "eu4r_papacy.33",
}

local DECISIONS = {
  check = "eu4r_check_curia_score",
  seize = "eu4r_seize_papal_regency",
  treasury = "eu4r_manage_curia_treasury",
}

-- cost_tier: 1 = 300, 2 = 400, 3 = 500 (eu4r_ui_treasury_tier).
local TREASURY_OPTIONS = {
  crusade = { widget = "do_crusade", event = EVENTS.crusade, cost_tier = 3, done = "EU4R_CURIA_UI_OPT_CRUSADE_DONE" },
  cathedral = { widget = "do_cathedral", event = EVENTS.cathedral, cost_tier = 2, done = "EU4R_CURIA_UI_OPT_CATHEDRAL_DONE" },
  envoy = { widget = "do_envoy", event = EVENTS.envoy, cost_tier = 1, done = "EU4R_CURIA_UI_OPT_ENVOY_DONE" },
  embezzle = { widget = "do_embezzle", event = EVENTS.embezzle, cost_tier = 3, done = "EU4R_CURIA_UI_OPT_EMBEZZLE_DONE" },
}

local WIDGET_TO_OPTION = {}
for key, opt in pairs(TREASURY_OPTIONS) do
  WIDGET_TO_OPTION[opt.widget] = key
end

local TAGS = require("tags")

-- Session-scoped state, rebuilt from the game whenever needed.
local player = nil
local catholic = false
local decisions = {}
local base_ready = false
local serial_ready = false
local curia_open = false
local treasury_open = false
local curia_msg = nil
local treasury_msg = nil
local pending = nil

local view = {
  controller = nil,
  frontrunner = nil,
  has_pap = false,
  leader_score = 0,
  own_total = 0,
  gap = 0,
  scores = { 0, 0, 0, 0, 0, 0, 0 },
  is_candidate = false,
  treasury_tier = 0,
  cooldown = nil,
}

local function T(key, values)
  local s = text.get(key, values)
  if s then
    return s
  end
  return key
end

local function err_text(err)
  if type(err) == "table" then
    if err.message and err.message ~= "" then
      return tostring(err.message)
    end
    if err.code then
      return tostring(err.code)
    end
  end
  return tostring(err)
end

local function trace_time(label, started)
  local ms = (os.clock() - started) * 1000
  if ms >= 10 then
    log("eu4r-curia-ui: " .. label .. " " .. string.format("%.0f", ms) .. " ms")
  end
  return ms
end

local function round3(v)
  return math.floor(v * 1000 + 0.5) / 1000
end

local function fmt_number(v)
  if type(v) ~= "number" then
    return "0"
  end
  local r = round3(v)
  if math.abs(r - math.floor(r + 0.5)) < 0.0005 then
    return string.format("%d", math.floor(r + 0.5))
  end
  local s = string.format("%.3f", r)
  s = s:gsub("0+$", ""):gsub("%.$", "")
  if s == "-0" then
    return "0"
  end
  return s
end

local function fmt_signed(v)
  local r = round3(v)
  local n = fmt_number(r)
  if r > 0 then
    return "§G+" .. n .. "§!"
  elseif r < 0 then
    return "§R" .. n .. "§!"
  end
  return n
end

local function fmt_total(v)
  local r = round3(v)
  local n = fmt_number(r)
  if r < 0 then
    return "§R" .. n .. "§!"
  end
  return n
end

local function date_text(d)
  if type(d) == "table" and d.year and d.month and d.day then
    return string.format("%d.%d.%d", d.year, d.month, d.day)
  end
  return "—"
end

local function tag_name(tag)
  if not tag or tag == "" then
    return "—"
  end
  local s = text.get("EU4R_CURIA_TAG_" .. tag)
  if s and s ~= "" then
    return s
  end
  return tag
end

local function new_view()
  return {
    controller = nil,
    frontrunner = nil,
    has_pap = false,
    leader_score = 0,
    own_total = 0,
    gap = 0,
    scores = { 0, 0, 0, 0, 0, 0, 0 },
    is_candidate = false,
    treasury_tier = 0,
    cooldown = nil,
  }
end

local function reset_state()
  player = nil
  catholic = false
  decisions = {}
  base_ready = false
  serial_ready = false
  curia_open = false
  treasury_open = false
  curia_msg = nil
  treasury_msg = nil
  pending = nil
  view = new_view()
end

-- Reads the session's country and decision view. Returns false when the game
-- cannot answer yet (for example in observe mode with no country in view).
local function read_base(game)
  local s = game.session.get()
  if not s then
    return false
  end
  if not s.player then
    player = nil
    catholic = false
    game.window.curia.entry.visible = false
    return false
  end
  player = s.player

  local list = game.decision.list()
  if not list then
    return false
  end
  decisions = {}
  for _, d in ipairs(list) do
    decisions[d.decision] = d
  end

  catholic = decisions[DECISIONS.check] ~= nil
  game.window.curia.entry.visible = catholic
  base_ready = true

  if not serial_ready then
    local serial = game.script.variable({ country = player }, "eu4r_ui_refresh_serial")
    if not (serial and serial.set) then
      game.script.set_variable({ country = player }, "eu4r_ui_refresh_serial", 0)
    end
    serial_ready = true
  end

  local flag = game.script.flag({ country = player }, "eu4r_curia_treasury_cd")
  view.cooldown = flag or { set = false, day = nil }
  return true
end

local function read_var(game, tag, name)
  local r = game.script.variable({ country = tag }, name)
  if r and r.value then
    return r.value
  end
  return 0
end

local function is_flag_set(game, tag, name)
  local f = game.script.flag({ country = tag }, name)
  return f ~= nil and f.set == true
end

-- Reads the maintained score variables and the holder ids that
-- eu4r_ui_identify_curia_holders_effect wrote into the player's variables.
local function read_full(game)
  local started = os.clock()
  local ok = read_base(game)
  if not ok or not player then
    return false
  end

  local own = 0
  for i, name in ipairs(SCORES) do
    local v = read_var(game, player, name)
    view.scores[i] = v
    own = own + v
  end
  -- Prefer the script's own total when it exists; the sum is the fallback
  -- for a save in which the mod has not evaluated this country yet.
  local total_state = game.script.variable({ country = player }, "eu4r_papal_score_total")
  view.own_total = (total_state and total_state.set) and total_state.value or own
  local pap_state = game.script.variable({ country = "PAP" }, "eu4r_papal_leader_score")
  view.has_pap = (pap_state ~= nil and pap_state.set == true)
  view.leader_score = (view.has_pap and pap_state.value) or 0
  view.gap = round3(view.leader_score - view.own_total)
  view.treasury_tier = math.floor(read_var(game, player, "eu4r_ui_treasury_tier") + 0.5)
  if view.treasury_tier < 0 then
    view.treasury_tier = 0
  elseif view.treasury_tier > 3 then
    view.treasury_tier = 3
  end
  view.is_candidate = is_flag_set(game, player, "eu4r_curia_candidate")

  local front_id = math.floor(read_var(game, player, "eu4r_ui_frontrunner_id") + 0.5)
  local controller_id = math.floor(read_var(game, player, "eu4r_ui_controller_id") + 0.5)
  view.frontrunner = TAGS[front_id] or nil
  view.controller = TAGS[controller_id] or nil
  trace_time("read_full total", started)
  return true
end

local function fire_refresh(game)
  local started = os.clock()
  local ok, err = game.script.fire_event({ country = player }, EVENTS.refresh)
  trace_time("script.fire_event " .. EVENTS.refresh, started)
  return ok, err
end

local function paint_curia(game)
  local w = game.window.curia
  if view.controller then
    w.controller.text = { text = tag_name(view.controller) }
  else
    w.controller.text = { text = T("EU4R_CURIA_UI_NONE") }
  end
  if view.frontrunner then
    w.frontrunner.text = {
      text = T("EU4R_CURIA_UI_VALUE_FRONTRUNNER", {
        NAME = tag_name(view.frontrunner),
        SCORE = fmt_number(view.leader_score),
      }),
    }
  else
    w.frontrunner.text = { text = T("EU4R_CURIA_UI_NOT_EVALUATED") }
  end
  w.own.text = {
    text = T("EU4R_CURIA_UI_VALUE_OWN", {
      TOTAL = fmt_total(view.own_total),
      GAP = fmt_signed(view.gap),
    }),
  }
  if view.is_candidate then
    w.rank.text = { text = T("EU4R_CURIA_UI_VALUE_ELIGIBLE") }
  else
    w.rank.text = { text = T("EU4R_CURIA_UI_VALUE_NOT_ELIGIBLE") }
  end
  for i = 1, #SCORES do
    w["score_" .. i].text = { text = fmt_signed(view.scores[i] or 0) }
  end
  w.total.text = { text = fmt_total(view.own_total) }
  w.treasury_line.text = { text = T("EU4R_CURIA_UI_TREASURY_TIER_" .. tostring(view.treasury_tier)) }

  local is_controller = view.controller ~= nil and view.controller == player
  local treasury_dec = decisions[DECISIONS.treasury]
  local treasury_ready = is_controller and treasury_dec ~= nil and treasury_dec.can == true
  if not is_controller then
    w.cooldown_line.text = { text = T("EU4R_CURIA_UI_COOLDOWN_NOT_CONTROLLER") }
  elseif treasury_ready then
    w.cooldown_line.text = { text = T("EU4R_CURIA_UI_COOLDOWN_READY") }
  elseif view.cooldown and view.cooldown.set then
    w.cooldown_line.text = {
      text = T("EU4R_CURIA_UI_COOLDOWN_WAIT", { DATE = date_text(view.cooldown.day) }),
    }
  else
    w.cooldown_line.text = { text = T("EU4R_CURIA_UI_COOLDOWN_READY") }
  end

  w.refresh.enabled = catholic
  w.treasury.enabled = treasury_ready
  if not is_controller then
    w.treasury.tooltip = { text = T("EU4R_CURIA_UI_TREASURY_TIP_NOT_CONTROLLER") }
  elseif not treasury_ready then
    w.treasury.tooltip = { text = T("EU4R_CURIA_UI_TREASURY_TIP_COOLDOWN") }
  else
    w.treasury.tooltip = { text = T("EU4R_CURIA_UI_TREASURY_TIP") }
  end

  local seize_dec = decisions[DECISIONS.seize]
  if seize_dec and seize_dec.can then
    w.seize.enabled = true
    w.seize.tooltip = { text = T("EU4R_CURIA_UI_SEIZE_TIP") }
  elseif seize_dec and seize_dec.reasons and #seize_dec.reasons > 0 then
    w.seize.enabled = false
    w.seize.tooltip = { text = table.concat(seize_dec.reasons, "\n") }
  else
    w.seize.enabled = false
    w.seize.tooltip = { text = T("EU4R_CURIA_UI_SEIZE_TIP_UNAVAILABLE") }
  end

  w.message.text = { text = curia_msg or T("EU4R_CURIA_UI_READY") }
end

local function paint_treasury(game)
  local w = game.window.treasury
  local tier = view.treasury_tier or 0
  local is_controller = view.controller ~= nil and view.controller == player
  local treasury_dec = decisions[DECISIONS.treasury]
  local ready = is_controller and treasury_dec ~= nil and treasury_dec.can == true
  local tier_text = T("EU4R_CURIA_UI_TIER_SHORT_" .. tostring(tier))

  if not is_controller then
    w.state.text = { text = T("EU4R_CURIA_UI_TREASURY_STATE_UNAVAILABLE", { TIER = tier_text }) }
  elseif not ready then
    w.state.text = { text = T("EU4R_CURIA_UI_TREASURY_STATE_COOLDOWN", { TIER = tier_text }) }
  elseif tier == 0 then
    w.state.text = { text = T("EU4R_CURIA_UI_TREASURY_STATE_EMPTY", { TIER = tier_text }) }
  else
    w.state.text = { text = T("EU4R_CURIA_UI_TREASURY_STATE_READY", { TIER = tier_text }) }
  end

  for _, opt in pairs(TREASURY_OPTIONS) do
    local button = w[opt.widget]
    local enabled = ready and tier >= opt.cost_tier
    button.enabled = enabled
    if not ready then
      button.tooltip = { text = T("EU4R_CURIA_UI_EXEC_TIP_COOLDOWN") }
    elseif tier < opt.cost_tier then
      button.tooltip = { text = T("EU4R_CURIA_UI_EXEC_TIP_NO_FUNDS") }
    else
      button.tooltip = { text = T("EU4R_CURIA_UI_EXEC_TIP") }
    end
  end

  w.status.text = { text = treasury_msg or T("EU4R_CURIA_UI_TREASURY_READY") }
end

-- Finishes a refresh after eu4r_papacy.90 has taken effect in the game.
local function finish_refresh(game, p)
  pending = nil
  read_full(game)
  if p.kind == "open" then
    curia_msg = nil
  elseif p.kind == "refresh" then
    if view.frontrunner then
      curia_msg = T("EU4R_CURIA_UI_MSG_REFRESHED", {
        LEADER = tag_name(view.frontrunner),
        SCORE = fmt_number(view.leader_score),
      })
    else
      curia_msg = T("EU4R_CURIA_UI_READY")
    end
  elseif p.kind == "action" then
    curia_msg = T(p.done_key)
  end
  if curia_open then
    paint_curia(game)
  end
  if treasury_open then
    paint_treasury(game)
  end
end

local function start_refresh_wait(game, kind)
  local serial_before = read_var(game, player, "eu4r_ui_refresh_serial")
  local ok, err = fire_refresh(game)
  if not ok then
    pending = nil
    read_full(game)
    curia_msg = T("EU4R_CURIA_UI_MSG_REFRESH_FAILED", { REASON = err_text(err) })
    if curia_open then
      paint_curia(game)
    end
    return
  end
  pending = {
    phase = "refresh",
    kind = kind,
    serial_before = serial_before,
    tries = 0,
    done_key = nil,
  }
end

local function start_action_wait(game, flag_name, before, done_key)
  pending = {
    phase = "action",
    flag = flag_name,
    flag_before = before or { set = false, day = nil },
    tries = 0,
    done_key = done_key,
  }
  curia_msg = T("EU4R_CURIA_UI_SETTLING")
  paint_curia(game)
end

local function open_treasury(game)
  if not curia_open or pending then
    return
  end
  read_base(game)
  local dec = decisions[DECISIONS.treasury]
  if not (view.controller == player and dec and dec.can) then
    curia_msg = T("EU4R_CURIA_UI_MSG_TREASURY_UNAVAILABLE")
    paint_curia(game)
    return
  end
  treasury_msg = nil
  game.window.open("treasury")
  paint_treasury(game)
end

local function run_treasury_option(game, option_key)
  local opt = TREASURY_OPTIONS[option_key]
  if not opt or not player or pending then
    return
  end
  read_base(game)
  local dec = decisions[DECISIONS.treasury]
  if not (view.controller == player and dec and dec.can) then
    treasury_msg = T("EU4R_CURIA_UI_EXEC_TIP_COOLDOWN")
    paint_treasury(game)
    return
  end
  if (view.treasury_tier or 0) < opt.cost_tier then
    treasury_msg = T("EU4R_CURIA_UI_MSG_NOT_ENOUGH")
    paint_treasury(game)
    return
  end

  local before = game.script.flag({ country = player }, "eu4r_curia_treasury_cd")
  local ok, err = game.script.fire_event({ country = player }, opt.event)
  if not ok then
    treasury_msg = T("EU4R_CURIA_UI_MSG_NOT_READY", { REASON = err_text(err) })
    paint_treasury(game)
    return
  end

  -- The option event sets the cooldown and spends the treasury. Wait until
  -- the game has applied it, then refresh the helper values and return to
  -- the Curia panel with the result.
  game.window.close("treasury")
  start_action_wait(game, "eu4r_curia_treasury_cd", before, opt.done)
end

local function request_seize(game)
  if pending then
    return
  end
  read_base(game)
  local dec = decisions[DECISIONS.seize]
  if not (dec and dec.can) then
    if dec and dec.reasons and #dec.reasons > 0 then
      curia_msg = T("EU4R_CURIA_UI_MSG_FAILED", { REASON = table.concat(dec.reasons, " ") })
    else
      curia_msg = T("EU4R_CURIA_UI_MSG_FAILED", { REASON = T("EU4R_CURIA_UI_SEIZE_TIP_UNAVAILABLE") })
    end
    paint_curia(game)
    return
  end

  local shields = { player }
  if view.has_pap then
    shields = { player, "PAP" }
  end
  game.popup {
    header = { key = "EU4R_CURIA_UI_POPUP_HEADER" },
    title = { key = "EU4R_CURIA_UI_POPUP_SEIZE_TITLE" },
    text = { key = "EU4R_CURIA_UI_POPUP_SEIZE_TEXT" },
    shields = shields,
    buttons = {
      { text = { key = "EU4R_CURIA_UI_POPUP_CANCEL" } },
      {
        text = { key = "EU4R_CURIA_UI_POPUP_CONFIRM" },
        action = function(game, popup)
          local before = game.script.flag({ country = player }, "actual_papal_controller")
          local ok, err = game.decision.take(DECISIONS.seize)
          if ok then
            start_action_wait(game, "actual_papal_controller", before, "EU4R_CURIA_UI_MSG_SEIZE_DONE")
          else
            read_base(game)
            curia_msg = T("EU4R_CURIA_UI_MSG_FAILED", { REASON = err_text(err) })
            if curia_open then
              paint_curia(game)
            end
          end
        end,
      },
    },
  }
end

local function request_refresh(game)
  if pending then
    return
  end
  if not read_base(game) or not player then
    return
  end
  curia_msg = T("EU4R_CURIA_UI_REFRESHING")
  paint_curia(game)
  start_refresh_wait(game, "refresh")
end

-- Interface fragments are not used; the two windows are laid out here.
local windows = {
  curia = {
    size = { 560, 640 },
    title = { key = "EU4R_CURIA_UI_TITLE" },
    ribbon = "blue",
    close = true,
    moveable = true,
    panel = true,
    entry = {
      image = "gfx/interface/eu4r_curia_entry.tga",
      visible = false,
      tooltip = { key = "EU4R_CURIA_UI_TITLE" },
    },
    items = {
      { type = "text", name = "controller_label", text = { key = "EU4R_CURIA_UI_CONTROLLER" }, size = { 160, 22 }, at = { 24, 64 } },
      { type = "text", name = "controller", text = { key = "EU4R_CURIA_UI_NONE" }, size = { 352, 22 }, at = { 184, 64 } },
      { type = "text", name = "frontrunner_label", text = { key = "EU4R_CURIA_UI_FRONTRUNNER" }, size = { 160, 22 }, at = { 24, 88 } },
      { type = "text", name = "frontrunner", text = { key = "EU4R_CURIA_UI_NOT_EVALUATED" }, size = { 352, 22 }, at = { 184, 88 } },
      { type = "text", name = "own_label", text = { key = "EU4R_CURIA_UI_OWN" }, size = { 160, 22 }, at = { 24, 112 } },
      { type = "text", name = "own", text = { key = "EU4R_CURIA_UI_NOT_EVALUATED" }, size = { 352, 22 }, at = { 184, 112 } },
      { type = "text", name = "rank_label", text = { key = "EU4R_CURIA_UI_ELIGIBILITY" }, size = { 160, 22 }, at = { 24, 136 } },
      { type = "text", name = "rank", text = { key = "EU4R_CURIA_UI_VALUE_NOT_ELIGIBLE" }, size = { 352, 22 }, at = { 184, 136 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_SECTION" }, font = "heading", size = { 512, 28 }, at = { 24, 174 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_1" }, size = { 380, 22 }, at = { 24, 206 } },
      { type = "text", name = "score_1", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 206 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_2" }, size = { 380, 22 }, at = { 24, 230 } },
      { type = "text", name = "score_2", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 230 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_3" }, size = { 380, 22 }, at = { 24, 254 } },
      { type = "text", name = "score_3", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 254 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_4" }, size = { 380, 22 }, at = { 24, 278 } },
      { type = "text", name = "score_4", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 278 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_5" }, size = { 380, 22 }, at = { 24, 302 } },
      { type = "text", name = "score_5", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 302 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_6" }, size = { 380, 22 }, at = { 24, 326 } },
      { type = "text", name = "score_6", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 326 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_SCORE_7" }, size = { 380, 22 }, at = { 24, 350 } },
      { type = "text", name = "score_7", text = { text = "0" }, align = "right", size = { 126, 22 }, at = { 410, 350 } },
      { type = "text", name = "total_label", text = { key = "EU4R_CURIA_UI_TOTAL" }, font = "heading", size = { 200, 28 }, at = { 24, 384 } },
      { type = "text", name = "total", text = { text = "0" }, font = "heading", align = "right", size = { 126, 28 }, at = { 410, 384 } },
      { type = "text", name = "treasury_line", text = { key = "EU4R_CURIA_UI_TREASURY_TIER_0" }, size = { 512, 22 }, at = { 24, 428 } },
      { type = "text", name = "cooldown_line", text = { key = "EU4R_CURIA_UI_COOLDOWN_NOT_CONTROLLER" }, size = { 512, 22 }, at = { 24, 452 } },
      { type = "button", name = "refresh", text = { key = "EU4R_CURIA_UI_REFRESH" }, size = { 149, 31 }, at = { 24, 484 }, tooltip = { key = "EU4R_CURIA_UI_REFRESH_TIP" } },
      { type = "button", name = "treasury", text = { key = "EU4R_CURIA_UI_TREASURY_OPEN" }, size = { 149, 31 }, at = { 187, 484 }, tooltip = { key = "EU4R_CURIA_UI_TREASURY_TIP" } },
      { type = "button", name = "seize", text = { key = "EU4R_CURIA_UI_SEIZE" }, size = { 149, 31 }, at = { 350, 484 }, tooltip = { key = "EU4R_CURIA_UI_SEIZE_TIP" } },
      { type = "text", name = "message", text = { key = "EU4R_CURIA_UI_READY" }, size = { 512, 44 }, at = { 24, 526 } },
    },
  },

  treasury = {
    size = { 560, 640 },
    title = { key = "EU4R_CURIA_UI_TREASURY_TITLE" },
    ribbon = "blue",
    close = true,
    moveable = true,
    panel = false,
    items = {
      { type = "text", text = { key = "EU4R_CURIA_UI_TREASURY_INTRO" }, size = { 512, 44 }, at = { 24, 70 } },
      { type = "text", name = "state", text = { key = "EU4R_CURIA_UI_TREASURY_STATE_UNAVAILABLE", values = { TIER = "不足 300" } }, size = { 512, 22 }, at = { 24, 122 } },
      { type = "text", name = "opt_crusade", text = { key = "EU4R_CURIA_UI_OPT_CRUSADE" }, size = { 395, 22 }, at = { 24, 160 }, tooltip = { key = "EU4R_CURIA_UI_OPT_CRUSADE_TIP" } },
      { type = "button", name = "do_crusade", text = { key = "EU4R_CURIA_UI_EXEC" }, size = { 109, 31 }, at = { 427, 156 }, tooltip = { key = "EU4R_CURIA_UI_EXEC_TIP" } },
      { type = "text", name = "opt_cathedral", text = { key = "EU4R_CURIA_UI_OPT_CATHEDRAL" }, size = { 395, 22 }, at = { 24, 224 }, tooltip = { key = "EU4R_CURIA_UI_OPT_CATHEDRAL_TIP" } },
      { type = "button", name = "do_cathedral", text = { key = "EU4R_CURIA_UI_EXEC" }, size = { 109, 31 }, at = { 427, 220 }, tooltip = { key = "EU4R_CURIA_UI_EXEC_TIP" } },
      { type = "text", name = "opt_envoy", text = { key = "EU4R_CURIA_UI_OPT_ENVOY" }, size = { 395, 22 }, at = { 24, 288 }, tooltip = { key = "EU4R_CURIA_UI_OPT_ENVOY_TIP" } },
      { type = "button", name = "do_envoy", text = { key = "EU4R_CURIA_UI_EXEC" }, size = { 109, 31 }, at = { 427, 284 }, tooltip = { key = "EU4R_CURIA_UI_EXEC_TIP" } },
      { type = "text", name = "opt_embezzle", text = { key = "EU4R_CURIA_UI_OPT_EMBEZZLE" }, size = { 395, 22 }, at = { 24, 352 }, tooltip = { key = "EU4R_CURIA_UI_OPT_EMBEZZLE_TIP" } },
      { type = "button", name = "do_embezzle", text = { key = "EU4R_CURIA_UI_EXEC" }, size = { 109, 31 }, at = { 427, 348 }, tooltip = { key = "EU4R_CURIA_UI_EXEC_TIP" } },
      { type = "text", name = "status", text = { key = "EU4R_CURIA_UI_TREASURY_READY" }, size = { 512, 44 }, at = { 24, 416 } },
      { type = "text", text = { key = "EU4R_CURIA_UI_TREASURY_BACK_HINT" }, size = { 512, 22 }, at = { 24, 472 } },
    },
  },
}

return {
  windows = windows,

  on_session = function(game)
    reset_state()
    read_base(game)
  end,

  on_session_ended = function(game, reason)
    reset_state()
  end,

  on_country_in_view = function(game, country)
    local ok = read_base(game)
    if not ok then
      return
    end
    if not catholic then
      if curia_open then
        game.window.close("curia")
      end
    elseif curia_open and not pending then
      paint_curia(game)
    end
  end,

  on_day = function(game, date)
    -- The decision view is not ready on the first frame of a new session in
    -- some cases; retry cheaply until the entry button's state is known.
    if not base_ready then
      read_base(game)
    end
  end,

  on_month = function(game, date)
    local ok = read_base(game)
    if not ok then
      return
    end
    if not catholic then
      if curia_open then
        game.window.close("curia")
      end
      return
    end
    if curia_open then
      paint_curia(game)
    end
    if treasury_open then
      paint_treasury(game)
    end
  end,

  on_frame = function(game)
    if not pending or not player then
      return
    end
    local p = pending
    p.tries = p.tries + 1

    if p.phase == "action" then
      local f = game.script.flag({ country = player }, p.flag)
      local changed = false
      if p.flag == "actual_papal_controller" then
        changed = f ~= nil and f.set == true
      elseif f and f.set then
        if not (p.flag_before and p.flag_before.set) then
          changed = true
        else
          changed = date_text(f.day) ~= date_text(p.flag_before.day)
        end
      end
      if changed or p.tries >= 30 then
        local serial_before = read_var(game, player, "eu4r_ui_refresh_serial")
        local ok, err = fire_refresh(game)
        if not ok then
          pending = nil
          read_full(game)
          curia_msg = T("EU4R_CURIA_UI_MSG_REFRESH_FAILED", { REASON = err_text(err) })
          if curia_open then
            paint_curia(game)
          end
          return
        end
        pending = {
          phase = "refresh",
          kind = "action",
          serial_before = serial_before,
          tries = 0,
          done_key = p.done_key,
        }
      end
      return
    end

    -- phase == "refresh": wait until the event's serial change is visible.
    if p.tries < 2 then
      return
    end
    local serial = read_var(game, player, "eu4r_ui_refresh_serial")
    if serial ~= p.serial_before then
      finish_refresh(game, p)
    elseif p.tries >= 40 then
      pending = nil
      read_full(game)
      if p.kind == "refresh" then
        curia_msg = T("EU4R_CURIA_UI_MSG_REFRESH_TIMEOUT")
      elseif p.kind == "action" then
        curia_msg = T(p.done_key)
      else
        curia_msg = T("EU4R_CURIA_UI_MSG_REFRESH_TIMEOUT")
      end
      if curia_open then
        paint_curia(game)
      end
    end
  end,

  on_window = function(game, name, open)
    if name == "curia" then
      curia_open = open
      if open then
        if not read_base(game) then
          game.window.close("curia")
          return
        end
        if not catholic then
          game.window.curia.entry.visible = false
          game.window.close("curia")
          return
        end
        if treasury_open then
          treasury_open = false
          game.window.close("treasury")
        end
        pending = nil
        curia_msg = T("EU4R_CURIA_UI_REFRESHING")
        paint_curia(game)
        start_refresh_wait(game, "open")
      elseif treasury_open then
        game.window.close("treasury")
      end
    elseif name == "treasury" then
      treasury_open = open
      if open then
        if pending then
          return
        end
        read_base(game)
        treasury_msg = nil
        paint_treasury(game)
      end
    end
  end,

  on_button = function(game, name, click)
    if not player or pending then
      return
    end
    if name == "curia.refresh" then
      request_refresh(game)
    elseif name == "curia.treasury" then
      open_treasury(game)
    elseif name == "curia.seize" then
      request_seize(game)
    else
      local window_name, widget = name:match("^([a-z_]+)%.([a-z_]+)$")
      if window_name == "treasury" and widget then
        local option_key = WIDGET_TO_OPTION[widget]
        if option_key then
          run_treasury_option(game, option_key)
        end
      end
    end
  end,
}
