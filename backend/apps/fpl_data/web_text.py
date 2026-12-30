"""Website API wording, English and Persian (see i18n.py).

Rules for this file:
- Every entry has "en" and "fa", with the SAME {placeholders} (a test enforces it).
- Numbers inside the text are always Latin digits: the LLM rewrite guard compares numbers literally.
- Player names, team codes and FPL news are never translated; they arrive as placeholders / parameters.
- Register: polite, plain written Persian.
"""

MESSAGES = {
    # ---- errors (shown to the visitor) ----
    "err_same_players": {"en": "Choose two different players.", "fa": "دو بازیکن متفاوت انتخاب کنید."},
    "err_horizon": {
        "en": "Choose between 1 and {max} gameweeks to look ahead.",
        "fa": "تعداد گیم‌ویک‌های آینده را بین 1 تا {max} انتخاب کنید.",
    },
    "err_players_not_found": {"en": "One or both players not found.", "fa": "یک یا هر دو بازیکن پیدا نشدند."},
    "err_position_mismatch": {"en": "Players must be in the same position.", "fa": "بازیکنان باید در یک پست باشند."},
    "err_no_gameweek": {"en": "No active gameweek found.", "fa": "گیم‌ویک فعالی پیدا نشد."},
    "err_compare_not_enough_data": {
        "en": "Not enough finished-gameweek data to compare players yet.",
        "fa": "هنوز داده‌ی گیم‌ویک‌های تمام‌شده برای مقایسه‌ی بازیکنان کافی نیست.",
    },
    "err_fixtures_not_synced": {
        "en": "Fixtures for {gameweek} are not synced yet.",
        "fa": "برنامه‌ی بازی‌های {gameweek} هنوز همگام‌سازی نشده است.",
    },
    "err_team_not_found": {
        "en": "Team not found. Check the link or ID.",
        "fa": "تیم پیدا نشد. لینک یا شناسه را بررسی کنید.",
    },
    "err_fpl_error": {
        "en": "The FPL service returned an error. Try again in a moment.",
        "fa": "سرویس FPL خطا داد. کمی بعد دوباره تلاش کنید.",
    },
    "err_fpl_unreachable": {
        "en": "Could not reach the FPL service. Try again in a moment.",
        "fa": "اتصال به سرویس FPL برقرار نشد. کمی بعد دوباره تلاش کنید.",
    },
    "err_no_finished_gameweek": {"en": "No finished gameweek yet.", "fa": "هنوز گیم‌ویک تمام‌شده‌ای وجود ندارد."},
    "err_squad_not_enough_data": {
        "en": "Not enough finished-gameweek data yet.",
        "fa": "هنوز داده‌ی گیم‌ویک‌های تمام‌شده کافی نیست.",
    },
    "err_not_enough_gameweeks": {
        "en": "Not enough finished gameweeks yet (need at least {n}).",
        "fa": "هنوز گیم‌ویک تمام‌شده‌ی کافی وجود ندارد (دست‌کم {n} لازم است).",
    },
    "err_no_team_id": {
        "en": "Could not find a team ID in that link.",
        "fa": "شناسه‌ی تیم در این لینک پیدا نشد.",
    },
    "err_xp_not_enough_matches": {
        "en": "Not enough finished matches yet to estimate expected points.",
        "fa": "هنوز تعداد بازی‌های تمام‌شده برای برآورد امتیاز مورد انتظار کافی نیست.",
    },
    "err_xp_not_enough_goals": {
        "en": "Not enough goals scored yet to estimate expected points.",
        "fa": "هنوز تعداد گل‌ها برای برآورد امتیاز مورد انتظار کافی نیست.",
    },
    "err_squad_no_match": {
        "en": "Could not match that squad to the player data yet.",
        "fa": "هنوز نتوانستیم این ترکیب را با داده‌ی بازیکنان تطبیق دهیم.",
    },

    # ---- compare: field labels (breakdown[key].label) ----
    "label_form": {"en": "Form", "fa": "فرم"},
    "label_points_season": {"en": "Season Points", "fa": "امتیاز فصل"},
    "label_points_recent": {"en": "Recent Points", "fa": "امتیاز اخیر"},
    "label_xgi_recent": {"en": "Recent xGI", "fa": "xGI اخیر"},
    "label_xgi_season": {"en": "Season xGI", "fa": "xGI فصل"},
    "label_xgc_season": {"en": "Expected Goals Conceded (per 90)", "fa": "گل مورد انتظار خورده (هر 90 دقیقه)"},
    "label_cs_season": {"en": "Clean Sheets", "fa": "کلین‌شیت"},
    "label_bps_recent": {"en": "Shot-stopping (BPS)", "fa": "مهار شوت (BPS)"},
    "label_dc_recent": {"en": "Defensive Actions", "fa": "اقدامات دفاعی"},
    "label_fixtures_fdr": {"en": "Fixture Ease", "fa": "آسانی بازی‌ها"},
    "label_team_strength": {"en": "Team Strength", "fa": "قدرت تیم"},
    "label_minutes_per_game": {"en": "Minutes", "fa": "دقایق بازی"},

    # ---- compare: field descriptions ----
    "desc_form": {
        "en": "His overall form this season and his form over the last 5 games.",
        "fa": "فرم کلی او در این فصل و فرمش در 5 بازی اخیر.",
    },
    "desc_xgi_recent": {
        "en": "The goals and assists his chances suggest he should get, per 90 minutes, over his last 5 games.",
        "fa": "گل و پاس گلی که موقعیت‌هایش نشان می‌دهد باید می‌گرفت، در هر 90 دقیقه و در 5 بازی اخیر.",
    },
    "desc_xgi_season": {
        "en": "The goals and assists his chances suggest he should get, per 90 minutes, over the whole season.",
        "fa": "گل و پاس گلی که موقعیت‌هایش نشان می‌دهد باید می‌گرفت، در هر 90 دقیقه و در کل فصل.",
    },
    "desc_xgc_season": {
        "en": "Expected goals conceded per 90 minutes while he is on the pitch. Lower is better.",
        "fa": "گل خورده‌ی مورد انتظار در هر 90 دقیقه‌ی حضورش در زمین. عدد کمتر بهتر است.",
    },
    "desc_cs_season": {
        "en": "Clean sheets per 90 minutes this season.",
        "fa": "کلین‌شیت در هر 90 دقیقه در این فصل.",
    },
    "desc_bps_recent": {
        "en": "Bonus Points System score per 90 minutes over his last 5 games.",
        "fa": "امتیاز سیستم پاداش (BPS) در هر 90 دقیقه در 5 بازی اخیر.",
    },
    "desc_dc_recent": {
        "en": "Tackles, blocks, clearances and similar actions per game, which can earn extra FPL points.",
        "fa": "تکل، بلاک، دفع توپ و اقدامات مشابه در هر بازی که می‌تواند امتیاز اضافه‌ی FPL بیاورد.",
    },
    "desc_team_strength": {
        "en": "How well his team is doing, mostly from real results this season and in the last 5 matches.",
        "fa": "عملکرد تیم او؛ بیشتر بر پایه‌ی نتایج واقعی این فصل و 5 بازی اخیر.",
    },
    "desc_fixtures_fdr": {
        "en": "How easy his upcoming fixtures look. A higher value on the chart means an easier run.",
        "fa": "آسانی بازی‌های پیش رو. مقدار بالاتر در نمودار یعنی برنامه‌ی آسان‌تر.",
    },
    "desc_minutes_per_game": {
        "en": "Average minutes in the games he plays.",
        "fa": "میانگین دقایق او در بازی‌هایی که انجام می‌دهد.",
    },

    # ---- compare: display strings ----
    "no_upcoming_fixture": {"en": "No upcoming fixture", "fa": "بدون بازی پیش رو"},
    "out_of_10": {"en": "{n} / 10", "fa": "{n} از 10"},
    "pts_total": {"en": "{n} pts", "fa": "{n} امتیاز"},
    "pts_recent_one": {"en": "{points} pts in last game", "fa": "{points} امتیاز در بازی اخیر"},
    "pts_recent_other": {"en": "{points} pts in last {n} games", "fa": "{points} امتیاز در {n} بازی اخیر"},
    # The form row shows the last games first (that is what the verdict is built on), the season total under it.
    "pts_window_one": {"en": "in last game", "fa": "در بازی اخیر"},
    "pts_window_other": {"en": "in last {n} games", "fa": "در {n} بازی اخیر"},
    "pts_season": {"en": "{n} pts this season", "fa": "{n} امتیاز در کل فصل"},

    # ---- compare: labels of the verdict paragraphs ----
    "verdict_label_pick": {"en": "The pick", "fa": "انتخاب"},
    "verdict_label_summary": {"en": "Summary", "fa": "خلاصه"},
    "verdict_label_other": {"en": "On the other side", "fa": "در سمت دیگر"},
    "verdict_label_bottom": {"en": "Bottom line", "fa": "جمع‌بندی"},

    # ---- compare: status words used inside notes ----
    "status_i": {"en": "injured", "fa": "مصدوم"},
    "status_s": {"en": "suspended", "fa": "محروم"},
    "status_u": {"en": "unavailable", "fa": "غایب"},
    "status_n": {"en": "not in the squad", "fa": "خارج از فهرست تیم"},
    "status_d": {"en": "doubtful", "fa": "مشکوک"},

    # ---- compare: notes next to a player ----
    "note_out": {
        "en": "Ruled out for the next gameweek ({label}), so he is not recommended as a pick.",
        "fa": "برای گیم‌ویک بعد خارج از دسترس است ({label})، پس به‌عنوان انتخاب پیشنهاد نمی‌شود.",
    },
    "note_doubt": {
        "en": "Doubtful for the next gameweek (about a {pct}% chance of playing).",
        "fa": "برای گیم‌ویک بعد مشکوک است (حدود {pct}% شانس بازی).",
    },
    "note_news": {"en": " News: {news}.", "fa": " خبر: {news}."},
    "note_score_when_fit": {
        "en": " His score only shows how well he plays when fit.",
        "fa": " امتیازش فقط نشان می‌دهد در صورت سالم بودن چقدر خوب بازی می‌کند.",
    },
    "note_no_games": {
        "en": "Has not played any minutes this season, so there is nothing to judge him on yet.",
        "fa": "در این فصل هنوز دقیقه‌ای بازی نکرده، پس چیزی برای قضاوت درباره‌اش وجود ندارد.",
    },
    "note_absent_long": {
        "en": ("Has not played in the last {window} gameweeks (last appeared in gameweek {last_gw}). "
               "His numbers come from his last {last_apps} games, so they may be out of date."),
        "fa": ("در {window} گیم‌ویک اخیر بازی نکرده (آخرین بازی‌اش در گیم‌ویک {last_gw} بود). "
               "آمارش از {last_apps} بازی آخرش است و ممکن است قدیمی باشد."),
    },
    "note_returned_one": {
        "en": ("Just back after missing about {missed} gameweeks, with {n} game played since. "
               "The rest of his numbers are from before the break, so he may not be at full minutes yet."),
        "fa": ("تازه پس از حدود {missed} گیم‌ویک غیبت برگشته و از آن زمان {n} بازی انجام داده. "
               "بقیه‌ی آمارش مربوط به پیش از غیبت است و ممکن است هنوز دقایق کامل بازی نکند."),
    },
    "note_returned_other": {
        "en": ("Just back after missing about {missed} gameweeks, with {n} games played since. "
               "The rest of his numbers are from before the break, so he may not be at full minutes yet."),
        "fa": ("تازه پس از حدود {missed} گیم‌ویک غیبت برگشته و از آن زمان {n} بازی انجام داده. "
               "بقیه‌ی آمارش مربوط به پیش از غیبت است و ممکن است هنوز دقایق کامل بازی نکند."),
    },
    "note_absent_low": {
        "en": ("Played only {window_apps} of the last {window} gameweeks. "
               "His numbers only count the games he actually played."),
        "fa": ("فقط در {window_apps} گیم‌ویک از {window} گیم‌ویک اخیر بازی کرده. "
               "آمارش فقط بازی‌هایی را که واقعاً انجام داده حساب می‌کند."),
    },
    "note_low_sample": {
        "en": "Very little playing time this season, so his numbers are less reliable.",
        "fa": "در این فصل زمان بازی‌اش بسیار کم بوده، پس آمارش اطمینان کمتری دارد.",
    },

    # ---- compare: cautions above the cards ----
    "caution_ruled_out": {
        "en": "{name} is ruled out for the next gameweek, so he is not recommended, whatever his numbers.",
        "fa": "{name} برای گیم‌ویک بعد خارج از دسترس است، پس صرف‌نظر از آمارش پیشنهاد نمی‌شود.",
    },
    "caution_both_out": {
        "en": "Both players are ruled out for the next gameweek. Neither is a good pick right now.",
        "fa": "هر دو بازیکن برای گیم‌ویک بعد خارج از دسترس‌اند. فعلاً هیچ‌کدام انتخاب خوبی نیستند.",
    },
    "caution_tie_doubtful_one": {
        "en": "{names} is doubtful for the next gameweek. Check the latest news before choosing.",
        "fa": "{names} برای گیم‌ویک بعد مشکوک است. پیش از انتخاب، آخرین خبرها را بررسی کنید.",
    },
    "caution_tie_doubtful_other": {
        "en": "{names} are doubtful for the next gameweek. Check the latest news before choosing.",
        "fa": "{names} برای گیم‌ویک بعد مشکوک‌اند. پیش از انتخاب، آخرین خبرها را بررسی کنید.",
    },
    "caution_doubtful_winner": {
        "en": ("{name} has the higher score but is doubtful for the next gameweek. "
               "Check the latest news before choosing him."),
        "fa": ("{name} امتیاز بالاتری دارد اما برای گیم‌ویک بعد مشکوک است. "
               "پیش از انتخاب، آخرین خبرها را بررسی کنید."),
    },

    # ---- squad insights: titles, tiers, positions ----
    "title_another_chance": {"en": "Worth another chance", "fa": "ارزش یک شانس دیگر"},
    "title_move_on": {"en": "Time to move on", "fa": "وقت جابه‌جایی است"},
    "tier_best": {"en": "Top pick", "fa": "بهترین گزینه"},
    "tier_good": {"en": "Solid option", "fa": "گزینه‌ی مطمئن"},
    "tier_backup": {"en": "Backup option", "fa": "گزینه‌ی پشتیبان"},
    "plural_GKP": {"en": "goalkeepers", "fa": "دروازه‌بان‌ها"},
    "plural_DEF": {"en": "defenders", "fa": "مدافعان"},
    "plural_MID": {"en": "midfielders", "fa": "هافبک‌ها"},
    "plural_FWD": {"en": "forwards", "fa": "مهاجمان"},
    "plural_default": {"en": "players", "fa": "بازیکنان"},
    "singular_GKP": {"en": "goalkeeper", "fa": "دروازه‌بان"},
    "singular_DEF": {"en": "defender", "fa": "مدافع"},
    "singular_MID": {"en": "midfielder", "fa": "هافبک"},
    "singular_FWD": {"en": "forward", "fa": "مهاجم"},
    "singular_default": {"en": "player", "fa": "بازیکن"},
    "pct_top": {"en": "among the top third of {plural}", "fa": "در یک‌سوم برتر {plural} است"},
    "pct_above": {"en": "above the average for {plural}", "fa": "بالاتر از میانگین {plural} است"},
    "pct_bottom": {"en": "among the bottom third of {plural}", "fa": "در یک‌سوم پایین {plural} است"},
    "pct_below": {"en": "below the average for {plural}", "fa": "پایین‌تر از میانگین {plural} است"},
    "pct_around": {"en": "around the average for {plural}", "fa": "در حد میانگین {plural} است"},
    "points_note_above": {"en": ", above average for a {singular}", "fa": "، بالاتر از میانگین یک {singular}"},
    "points_note_about": {"en": ", about average for a {singular}", "fa": "، در حد میانگین یک {singular}"},
    "points_note_below": {"en": ", below average for a {singular}", "fa": "، پایین‌تر از میانگین یک {singular}"},
    "fixture_home": {"en": "{opponent} home", "fa": "{opponent} خانگی"},
    "fixture_away": {"en": "{opponent} away", "fa": "{opponent} خارج از خانه"},
    "fixture_sep": {"en": ", ", "fa": "، "},
    "news_default": {"en": "injured or suspended", "fa": "مصدوم یا محروم"},

    # ---- squad insights: fixture sentences and "case for moving on" clauses ----
    "slump_fx_good": {
        "en": " That is despite a favourable run of fixtures ({listing}).",
        "fa": " این در حالی است که برنامه‌ی بازی‌ها مساعد بوده ({listing}).",
    },
    "slump_fx_tough": {
        "en": " The next fixtures ({listing}) are tough, so a quick turnaround is unlikely.",
        "fa": " بازی‌های بعدی ({listing}) سخت است، پس بهبود سریع بعید است.",
    },
    "slump_fx_neutral": {
        "en": " His next fixtures are {listing}.",
        "fa": " بازی‌های بعدی‌اش {listing} است.",
    },
    "drv_form_points": {
        "en": "he has only {points} points in his last {games} games",
        "fa": "در {games} بازی اخیر فقط {points} امتیاز گرفته",
    },
    "drv_form_poor": {"en": "his recent form is poor", "fa": "فرم اخیرش ضعیف است"},
    "drv_fixtures": {
        "en": "a tough run of fixtures is coming up ({listing})",
        "fa": "بازی‌های سختی پیش رو دارد ({listing})",
    },
    "drv_no_fixture": {
        "en": "he has no fixture in the coming gameweeks",
        "fa": "در گیم‌ویک‌های آینده بازی ندارد",
    },
    "drv_team": {
        "en": "{team} have been out of form as a team",
        "fa": "تیم {team} فرم خوبی ندارد",
    },
    "drv_xgi": {
        "en": "his {xgi:.1f} xGI over the last {n} gameweeks ranks {phrase}",
        "fa": "{xgi:.1f} xGI او در {n} گیم‌ویک اخیر {phrase}",
    },
    "drv_xgc": {
        "en": "his defensive numbers ({xgc:.1f} xGC in the last {n} gameweeks) rank {phrase}",
        "fa": "آمار دفاعی‌اش ({xgc:.1f} xGC در {n} گیم‌ویک اخیر) {phrase}",
    },
    "drv_default": {
        "en": "his outlook for the next few gameweeks is below average",
        "fa": "چشم‌انداز او برای چند گیم‌ویک آینده زیر میانگین است",
    },

    # ---- squad insights: reason templates (same {fields} in both languages) ----
    "tpl_another_chance_attack": {
        "en": ("{name} has created {xgi:.1f} xGI over the last {n} gameweeks ({ga} goals and assists) "
               "but returned just {pts} points. His chance creation ranks {under_label}, while his points "
               "rank {pts_label}, so the returns are likely to follow."),
        "fa": ("{name} در {n} گیم‌ویک اخیر {xgi:.1f} xGI ساخته ({ga} گل و پاس گل) اما فقط {pts} امتیاز گرفته. "
               "آمار موقعیت‌سازی‌اش {under_label}؛ ولی امتیازهایش {pts_label}. "
               "پس احتمالاً امتیازها هم به‌زودی می‌رسند."),
    },
    "tpl_another_chance_defence": {
        "en": ("{name} has been solid at the back, conceding only {xgc:.1f} xGC over the last {n} gameweeks, "
               "yet has just {cs} clean sheets and {pts} points. His defensive numbers rank {under_label}, "
               "so the points should catch up."),
        "fa": ("{name} در دفاع محکم بوده و در {n} گیم‌ویک اخیر فقط {xgc:.1f} xGC خورده، "
               "اما تنها {cs} کلین‌شیت و {pts} امتیاز دارد. آمار دفاعی‌اش {under_label}؛ "
               "پس امتیازها باید به آمار برسند."),
    },
    "tpl_another_chance_mild_attack": {
        "en": ("{name} has {xgi:.1f} xGI over the last {n} gameweeks ({ga} goals and assists) for {pts} points. "
               "His numbers are a little better than his points, so a small bounce back is possible."),
        "fa": ("{name} در {n} گیم‌ویک اخیر {xgi:.1f} xGI دارد ({ga} گل و پاس گل) و {pts} امتیاز گرفته. "
               "آمارش کمی بهتر از امتیازهایش است، پس بهبود کوچکی ممکن است."),
    },
    "tpl_another_chance_mild_defence": {
        "en": ("{name} has conceded only {xgc:.1f} xGC over the last {n} gameweeks, with {cs} clean sheets and "
               "{pts} points. His defensive numbers are slightly better than his points, "
               "so a small bounce back is possible."),
        "fa": ("{name} در {n} گیم‌ویک اخیر فقط {xgc:.1f} xGC خورده و {cs} کلین‌شیت و {pts} امتیاز دارد. "
               "آمار دفاعی‌اش کمی بهتر از امتیازهایش است، پس بهبود کوچکی ممکن است."),
    },
    "tpl_move_on_watch": {
        "en": ("{name} has {recent_pts} points in his last {games} games ({ppg:.1f} a game{points_note}). "
               "Nothing alarming yet, but his outlook is the weakest in your starting XI, so keep an eye on him."),
        "fa": ("{name} در {games} بازی اخیر {recent_pts} امتیاز گرفته ({ppg:.1f} در هر بازی{points_note}). "
               "هنوز نگران‌کننده نیست، اما چشم‌انداز او ضعیف‌ترین در ترکیب اصلی شماست؛ حواستان به او باشد."),
    },
    "tpl_move_on_unavailable": {
        "en": "{name} is not available ({news}). Consider a replacement.",
        "fa": "{name} در دسترس نیست ({news}). یک جایگزین در نظر بگیرید.",
    },
    "tpl_move_on_minutes": {
        "en": ("{name} is averaging only {mpg:.0f} minutes per gameweek lately, "
               "so the points are unlikely to come."),
        "fa": "{name} اخیراً در هر گیم‌ویک میانگین فقط {mpg:.0f} دقیقه بازی کرده، پس امتیاز زیادی بعید است.",
    },
    "tpl_move_on_slump": {
        "en": ("{name} has returned just {recent_pts} points in his last {games} games "
               "({ppg:.1f} a game, against {earlier_ppg:.1f} a game earlier in the season).{slump_fixtures}"),
        "fa": ("{name} در {games} بازی اخیر فقط {recent_pts} امتیاز گرفته "
               "({ppg:.1f} در هر بازی، در برابر {earlier_ppg:.1f} در هر بازی پیشتر در فصل).{slump_fixtures}"),
    },
    "tpl_move_on_outlook": {
        "en": ("{name} has {recent_pts} points in his last {games} games ({ppg:.1f} a game{points_note}). "
               "The case for moving on: {drivers}."),
        "fa": ("{name} در {games} بازی اخیر {recent_pts} امتیاز گرفته ({ppg:.1f} در هر بازی{points_note}). "
               "دلیل جابه‌جایی: {drivers}."),
    },

    # ---- expected points: verdict words and notes ----
    "v_out": {"en": "Out", "fa": "خارج"},
    "v_doubt": {"en": "Doubt", "fa": "مشکوک"},
    "v_no_game": {"en": "No game", "fa": "بدون بازی"},
    "v_unlikely": {"en": "Unlikely to play", "fa": "بعید است بازی کند"},
    "v_rotation": {"en": "Rotation risk", "fa": "خطر تعویض"},
    "v_steady": {"en": "Steady", "fa": "معمولی"},
    "v_standout": {"en": "Standout", "fa": "برجسته"},
    "v_promising": {"en": "Promising", "fa": "امیدوارکننده"},
    "v_quiet": {"en": "Quiet", "fa": "کم‌بازده"},
    "v_safe": {"en": "Safe", "fa": "مطمئن"},
    "vn_not_available": {"en": "He is not available.", "fa": "در دسترس نیست."},
    "vn_in_doubt": {"en": "His availability is in doubt.", "fa": "حضورش در بازی مشکوک است."},
    "vn_standout": {
        "en": "One of the strongest options in his position right now.",
        "fa": "در حال حاضر یکی از قوی‌ترین گزینه‌های پست خودش است.",
    },
    "vn_promising": {"en": "A good outlook for the week.", "fa": "چشم‌انداز خوبی برای این هفته دارد."},
    "vn_safe": {
        "en": "Plays almost every week and should bring steady points.",
        "fa": "تقریباً هر هفته بازی می‌کند و باید امتیاز پایداری بیاورد.",
    },
    "vn_steady": {
        "en": "Fine to start, but nothing special is expected.",
        "fa": "برای شروع مشکلی ندارد، اما انتظار خاصی نمی‌رود.",
    },
    "vn_quiet": {"en": "Not expected to score much this week.", "fa": "انتظار امتیاز زیادی در این هفته نمی‌رود."},
    "vn_rotation": {"en": "He may not start this week.", "fa": "ممکن است این هفته ثابت بازی نکند."},
    "vn_unlikely": {"en": "He is unlikely to play this week.", "fa": "بعید است این هفته بازی کند."},
    "vn_no_game": {
        "en": "Blank gameweek: his team has no match.",
        "fa": "گیم‌ویک بدون بازی: تیمش مسابقه ندارد.",
    },
    "flag_slump": {
        "en": "His recent games have been well below his usual level.",
        "fa": "بازی‌های اخیرش خیلی پایین‌تر از سطح معمولش بوده است.",
    },
    "flag_outlook": {
        "en": "His overall outlook is below average right now.",
        "fa": "چشم‌انداز کلی او فعلاً زیر میانگین است.",
    },
    "flag_minutes": {"en": "He is losing minutes.", "fa": "دقایق بازی‌اش کم شده است."},
    "form_note": {
        "en": "Decent numbers overall, but his recent form is only modest.",
        "fa": "آمار کلی‌اش خوب است، اما فرم اخیرش فقط متوسط است.",
    },
    "top_team_note": {
        "en": "Faces one of the strongest teams, so don't expect much.",
        "fa": "با یکی از قوی‌ترین تیم‌ها روبه‌رو است، پس انتظار زیادی نداشته باشید.",
    },
    "double_gameweek_suffix": {"en": " Double gameweek.", "fa": " گیم‌ویک دوبل است."},

    # ---- expected points: captain and page notes ----
    "cap_double": {"en": "Double gameweek", "fa": "گیم‌ویک دوبل"},
    "cap_home": {"en": "Home vs {opponent}", "fa": "خانگی مقابل {opponent}"},
    "cap_away": {"en": "Away at {opponent}", "fa": "خارج از خانه مقابل {opponent}"},
    "cap_easy": {"en": "Easy fixture", "fa": "بازی آسان"},
    "cap_premium": {"en": "Premium player", "fa": "بازیکن ممتاز"},
    "cap_sure": {"en": "Almost certain to play", "fa": "تقریباً مطمئن به بازی"},
    "lineup_note": {
        "en": ("The starting XI is the lineup of your last known gameweek with your transfers applied; "
               "FPL does not publish the lineup for the upcoming gameweek before its deadline."),
        "fa": ("ترکیب اصلی همان ترکیب آخرین گیم‌ویک شناخته‌شده‌ی شما با اعمال نقل‌وانتقالاتتان است؛ "
               "FPL ترکیب گیم‌ویک آینده را پیش از ددلاین منتشر نمی‌کند."),
    },
    "captain_note": {
        "en": ("No safe captain pick this week: your fit attackers either face a top-5 side, are doubtful "
               "or are unlikely to play."),
        "fa": ("این هفته کاپیتان مطمئنی وجود ندارد: مهاجمان سالم شما یا با یکی از 5 تیم برتر روبه‌رو هستند، "
               "یا مشکوک‌اند یا بعید است بازی کنند."),
    },
}
