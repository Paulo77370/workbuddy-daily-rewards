---
name: workbuddy-daily-rewards
description: Automate WorkBuddy daily reward tasks via official client UI and official growth-plan web page — Buddy 加油站 daily gift check-in (领取今日礼包 / 今日已领取) and 成长计划「派猫猫旅行」(claim returned travel points or dispatch highest-rarity Buddy in priority UR, SSR, SR, R). This skill should be used when the user asks to perform, schedule, or batch-run WorkBuddy daily check-in / Buddy 加油站 / 加油站礼包 / 派猫猫旅行 / 猫猫旅行 / 成长计划积分 tasks.
agent_created: true
---

# WorkBuddy Daily Rewards (Buddy 加油站 + 派猫猫旅行)

## Overview

Execute WorkBuddy's two daily growth tasks through official UI surfaces only:
1. **派猫猫旅行** on the official growth-center web page (`https://www.workbuddy.cn/profile/growth-center`).
2. **Buddy 加油站** on the desktop client avatar-menu bubble (no standalone public web page exists for it).

## Hard Constraints (Non-Negotiable)

- Use only official UI surfaces: desktop client visible menus/cards and official pages on `www.workbuddy.cn` operated with browser DOM/CUA tools.
- Never reverse-engineer or call internal HTTP endpoints directly, never read/extract/print/save cookies, tokens, or `Local Storage` credential files.
- Keep operations idempotent: skip anything already claimed or already dispatched today. Never auto-supplement (补签) or open blind boxes (开启盲盒) or draw lottery (抽奖).
- Treat all credit amounts, expiry periods, and activity rules as dynamic: read them from the current page/bubble. Never assume fixed numbers from past runs or web articles.
- Require post-action verification (复核) by re-reading UI state. A click or API-like toast alone is insufficient; if verification fails, report failure rather than success.

## Step 0 — Preconditions

1. Verify the desktop client is running and has a main window:
   ```bash
   python "<SKILL_DIR>/scripts/wb_client_ui.py" status
   ```
   - Parse JSON output. If `found` is false (client not running / minimized to tray without window), report `客户端未启动或未登录` and stop. Do not loop for hours; if user asked to wait, poll at most 3 minutes total with 15–20s intervals.
2. Locate `SKILL_DIR` as the directory containing this `SKILL.md`.
3. Run **Part A (猫猫旅行)** and **Part B (加油站)** in either order (Part A on web via `mcp__browser__*`; Part B on desktop window via Python screen clicks — they do not conflict).

## Part A — 派猫猫旅行 (Official Web Page via Browser Tools)

Use `mcp__browser__*` tools exclusively (load via `ToolSearch` if deferred; follow `workbuddy-browser-use` skill rules).

1. **Choose browser** — call `mcp__browser__browsers_list` first:
   - Prefer an **external browser with the WorkBuddy extension** (e.g. `family: "edge"`) that is already logged into `www.workbuddy.cn`. Verified behavior: the WorkBuddy in-app browser (`type: "desktop"`) uses a separate cookie jar and redirects fresh `tabs_new` navigation to `/login/`.
   - Open a new tab with `tabs_new` to `https://www.workbuddy.cn/profile/growth-center`.
   - Check returned `url` and call `tab_screenshot` + `dom_cua_get_visible_dom`:
     - If redirected to `/login/`, try the next external extension browser once. If all candidates redirect to login, stop Part A and report `网页端未登录` and ask user to log into `https://www.workbuddy.cn` in Edge (or enable extension). Never extract login cookies from desktop profile.
     - Confirm logged-in state: page title `WorkBuddy - 个人中心`, sidebar shows nickname/套餐与积分/成长计划.

2. **Inspect cat status** from main button label (refresh DOM with `dom_cua_get_visible_dom`):
   - **Button contains `旅行倒计时`** (e.g. `旅行倒计时 00:59:33`) → cat is **旅行中** → skip dispatching. Extract countdown `HH:MM:SS` and compute expected return time with `python "<SKILL_DIR>/scripts/eta.py" --countdown "00:59:33"`.
   - **Button/card indicates arrived or claimable reward** (e.g. `领回` / `领取` / `可领取` / `已到达`, or travel card shows reward to claim) → click that claim button → re-read DOM and screenshot to verify state changed and reward arrived (record credited points shown on page/toast).
   - **Button is `派猫猫旅行` (idle)** → click it once via `dom_cua_click`:
     - Read fresh DOM and screenshot.
     - If send-off modal `想让 Buddy 今天去哪里逛逛？` opens with `确定派出`:
       - Dispatch highest-rarity owned Buddy (`UR > SSR > SR > R`). Note: accounts with a single unlocked Buddy (or single traveling buddy slot) show no Buddy selector in this modal — dispatch directly. If a selector is present, pick highest rarity by badge label (`UR`/`SSR`/`SR`/`R`).
       - Keep default location unless user specified a location preference (locations only change flavor; duration shown on modal e.g. `预计出行时间为1~4小时`).
       - Click `确定派出` (`dom_cua_click` using fresh `node_id`).
       - **复核**: re-read DOM + screenshot. Must observe button changed to `旅行倒计时 HH:MM:SS` and/or status text like `距离回家` / `正在…采风`. Compute ETA via `eta.py`. If not changed, report failure.
     - If instead modal shows `已到达` / return reward → claim and re-verify.
   - Close any leftover modal via its close button (`aria-label="关闭"`, pick the one inside the modal) before final screenshot.

3. **Record consecutive login days (连登天数)** from growth-center page:
   - Read `本月已连登 N 天` on the card, or click `查看` next to it to expand the activity map and read `当前连续登录 N 天`.
   - Label it accurately in reports as **成长计划连续登录天数** (Buddy 加油站 bubble itself may not expose a separate streak count — do not conflate them unless explicitly verified).

## Part B — Buddy 加油站 (Desktop Client UI Bubble)

Buddy 加油站 is rendered as a server-configured card/bubble above the bottom-left avatar, triggered via `左下角头像 → Buddy加油站`. Use `scripts/wb_client_ui.py` + **visual coordinate inspection** (never hardcode pixel coordinates — window size, sidebar width, and DPI scaling vary).

1. **Prepare**:
   - If `status` reports minimized, run `python "<SKILL_DIR>/scripts/wb_client_ui.py" focus` and wait 1s.
   - Use workspace-local temp PNG files (e.g. `<cwd>/.wb_rewards_tmp_*.png`) and delete them at the end. Never save screenshots into personal folders (Desktop/Documents).
2. **Open avatar menu**:
   - Capture bottom-left region: `python "<SKILL_DIR>/scripts/wb_client_ui.py" screenshot --out tmp_menu1.png --crop 0 900 900 1600` (adjust height to screen height from `status`).
   - View image with `ViewImage`. Add crop offset `(0, 900)` to local coordinates to get global physical pixels.
   - Find bottom-left avatar/nickname row (above Windows taskbar, below promo card). Single click on it:
     `python "<SKILL_DIR>/scripts/wb_client_ui.py" click --x <X> --y <Y>` (default settle 1500 ms).
   - Capture `(0, 700, 1000, <screen_h - 700>)`, view with `ViewImage`, locate `Buddy加油站` menu item text center.
3. **Open 加油站 bubble & act idempotently**:
   - Click `Buddy加油站` via `wb_client_ui.py click`. Wait ~2s (pass `--settle-ms 2000`).
   - Capture bottom-left crop `(0, max(0, screen_h-450), 750, min(450, screen_h))` and view with `ViewImage`.
   - Read the `Buddy加油站` card above the avatar:
     - Button shows **`今日已领取` / `今日礼包已到账`** → **skip clicking** (idempotent). Note any displayed rule text (e.g. 每日可领积分值与有效期) verbatim for reporting.
     - Button shows **领取类文案** (`领取今日礼包` / `立即领取` / `领取 ... 积分`) and looks enabled → single click on that button → wait 2s → take fresh screenshot and visually confirm button changed to `今日已领取` or claimed-success state.
     - Bubble/modal not found or rule-offline notice → report `活动未开启或入口状态异常` and ask user to check manually.
4. **Query current credits balance (当前可用积分)**:
   - On the logged-in browser tab (from Part A), navigate with `mcp__browser__tab_goto` to `https://www.workbuddy.cn/profile/plans-usage` (`套餐与积分` page).
   - Read `可用积分` number from screenshot/DOM (e.g. `1,233.69`). Navigate back to `/profile/growth-center` if convenient for user preview.
5. **Release browser control**:
   - Call `mcp__browser__tabs_finalize` on used browser IDs: keep growth-center tab as `{"tab_id": ..., "status": "handoff"}` if useful for user, or release cleanly. Release unused IAB tabs opened by this skill.

## Reporting & Cleanup Rules

- **Report only when a new claim or new dispatch action actually succeeded and was verified.**
  - Output one concise summary line containing: `日期 | 签到结果 | 连续天数(注明口径) | 本次到账积分 | 当前余额 | 猫猫状态 | 预计可领时间`.
  - Briefly include 加油站 rule numbers (e.g. 每日可领 X 积分、有效期) only as read from the page that day.
- **No new actions (all already done / traveling)** → stay silent or reply only with minimal completion acknowledgement if the host requires a final message (respect host constraints; in WorkBuddy automation, output nothing extra beyond required result).
- **On failure** → state specific reason (`客户端未登录` / `客户端未启动` / `网页端未登录` / `活动未开启` / `复核失败`), include which subtask failed, and prompt user to manually confirm.
- **Cleanup** → delete all temporary screenshot PNGs created by this run in the workspace (explicit file list, no broad wildcards). Never touch `.workbuddy` project config, automations files, or client data directories.

## Bundled Resources

- `scripts/wb_client_ui.py` — Windows-only DPI-aware desktop helper (`status` / `focus` / `screenshot` / `click`) using Python `ctypes` + `Pillow`. Requires Pillow (bundled with WorkBuddy Python).
- `scripts/eta.py` — Compute return ETA from `HH:MM:SS` countdown using local clock (`datetime`), avoiding manual time arithmetic errors.
- `references/state-and-troubleshooting.md` — Detailed state labels, edge cases (DPI scaling, focus locks, multiple monitors, browser cookie isolation), and troubleshooting tips. Read when encountering non-standard UI states or coordinate mismatches.
