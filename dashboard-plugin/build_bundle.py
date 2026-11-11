#!/usr/bin/env python3
"""Build the Nexus dashboard IIFE: magicui.js + app.js → dist/index.js."""
import os

ROOT = os.path.expanduser("~/projects/evonexus-migration")
DIST = os.path.join(ROOT, "dashboard-plugin/nexus/dashboard/dist")
MAGICUI = os.path.join(DIST, "magicui.js")
HEADER = """\
/**
 * Nexus Dashboard Plugin — Magic UI edition
 *
 * EvoNexus roster dashboard: 38 agents, 193 skills, 8 cron jobs, kanban.
 * Built with Magic UI (MIT) — https://magicui.design
 * Uses the Hermes Plugin SDK (no external build step required).
 *
 * Routes consumed:
 *   GET /api/plugins/nexus/overview
 *   GET /api/plugins/nexus/agents
 *   GET /api/plugins/nexus/routines
 *   GET /api/plugins/nexus/health
 */
"""

# The dashboard application code (hand-written, uses React.createElement for
# maximum portability — no JSX, no build step).
APP = r"""
(function () {
  "use strict";

  var SDK = window.__HERMES_PLUGIN_SDK__;
  var React = SDK.React;
  var useState = SDK.hooks.useState;
  var useEffect = SDK.hooks.useEffect;
  var useMemo = SDK.hooks.useMemo;
  var Card = SDK.components.Card;
  var CardHeader = SDK.components.CardHeader;
  var CardTitle = SDK.components.CardTitle;
  var CardContent = SDK.components.CardContent;
  var Badge = SDK.components.Badge;
  var Button = SDK.components.Button;
  var Input = SDK.components.Input;
  var Select = SDK.components.Select;
  var SelectOption = SDK.components.SelectOption;
  var Separator = SDK.components.Separator;
  var Tabs = SDK.components.Tabs;
  var TabsList = SDK.components.TabsList;
  var TabsTrigger = SDK.components.TabsTrigger;
  var cn = SDK.utils.cn;
  var fetchJSON = SDK.fetchJSON;

  // Inject Magic UI keyframes once
  MUI.injectStyles();

  // ──────────────────────────────────────────────────────────────────
  // Magic UI component aliases
  var AnimatedGradientText = MUI.animated_gradient_text;
  var ShineBorder = MUI.shine_border;
  var AnimatedShinyText = MUI.animated_shiny_text;
  var AuroraText = MUI.aurora_text;
  var Marquee = MUI.marquee;
  var Meteors = MUI.meteors;
  var NeonGradientCard = MUI.neon_gradient_card;
  var Particles = MUI.particles;
  var PulsatingButton = MUI.pulsating_button;
  var RetroGrid = MUI.retro_grid;

  // ────────────────────────────────────────────────────────────────── API

  function useJSON(url) {
    var _s = useState(null); var data = _s[0]; var setData = _s[1];
    var _l = useState(true);  var loading = _l[0]; var setLoading = _l[1];
    var _e = useState(null);  var err = _e[0];   var setErr = _e[1];

    useEffect(function () {
      setLoading(true); setErr(null);
      fetchJSON(url)
        .then(function (d) { setData(d); })
        .catch(function (e) { setErr(e); })
        .finally(function () { setLoading(false); });
    }, [url]);

    return { data: data, loading: loading, err: err };
  }

  // ────────────────────────────────────────────────────────────────── header

  function Header(props) {
    var ov = props.ov;
    var sourceLabel = (ov.source && ov.source.repo)
      ? ov.source.repo.replace("https://github.com/", "")
      : "EvoNexus";
    return React.createElement(
      "div",
      { className: "relative overflow-hidden rounded-xl border border-border/60 bg-card/80 p-6 mb-6" },
      React.createElement(Meteors, { number: 30, className: "opacity-30" }),
      React.createElement(
        "div",
        { className: "relative z-10 flex flex-wrap items-end gap-4" },
        React.createElement(
          "div",
          { className: "flex-1 min-w-0" },
          React.createElement(AuroraText, { className: "text-3xl font-bold tracking-tight" },
            "Nexus"
          ),
          React.createElement("p", { className: "text-xs text-muted-foreground mt-1" },
            "EvoNexus roster · " + sourceLabel
          )
        ),
        React.createElement(
          AnimatedShinyText,
          { className: "text-sm font-medium", speed: 6 },
          "38 agents · 193 skills"
        )
      )
    );
  }

  // ────────────────────────────────────────────────────────────────── overview

  function StatCardShiny(props) {
    var label = props.label, value = props.value, sub = props.sub;
    return React.createElement(
      ShineBorder,
      { borderWidth: 1.5, duration: 12, shineColor: ["#3b82f6", "#8b5cf6", "#ec4899"], className: "rounded-lg" },
      React.createElement(
        Card,
        { className: "bg-card/90 backdrop-blur-sm border-0" },
        React.createElement(
          CardContent,
          { className: "pt-4 pb-4" },
          React.createElement("p", { className: "text-xs text-muted-foreground uppercase tracking-wider" }, label),
          React.createElement("p", { className: "text-2xl font-bold mt-1 tabular-nums" },
            typeof value === "number" ? value.toLocaleString() : value
          ),
          sub && React.createElement("p", { className: "text-xs text-muted-foreground mt-1" }, sub)
        )
      )
    );
  }

  function OverviewSection(props) {
    var ov = props.ov;
    var kanbanTotal = (ov.kanban && ov.kanban.total) || 0;
    var kanbanBoards = (ov.kanban && ov.kanban.boards) || [];
    var kanbanSub = kanbanBoards.length
      ? kanbanBoards.map(function (b) { return b.name + ":" + b.total; }).join(" \u00b7 ")
      : "\u2014";

    return React.createElement(
      "div",
      { className: "grid grid-cols-2 md:grid-cols-4 gap-3 mb-6" },
      React.createElement(StatCardShiny, { label: "Agents", value: ov.agents || 0, sub: "migrated from EvoNexus" }),
      React.createElement(StatCardShiny, { label: "Unique Skills", value: ov.skills_unique || 0, sub: (ov.skills_placements || 0) + " placements" }),
      React.createElement(StatCardShiny, { label: "Cron Jobs", value: ov.cron_total || 0, sub: (ov.cron_active || 0) + " active / " + (ov.cron_paused || 0) + " paused" }),
      React.createElement(StatCardShiny, { label: "Kanban", value: kanbanTotal, sub: kanbanSub })
    );
  }

  // ────────────────────────────────────────────────────────────────── agents

  function AgentsTab() {
    var _a = useState([]); var agents = _a[0]; var setAgents = _a[1];
    var _f = useState("");  var filter = _f[0]; var setFilter = _f[1];
    var _s = useState("name"); var sort = _s[0]; var setSort = _s[1];

    var result = useJSON("/api/plugins/nexus/agents");

    useEffect(function () {
      if (result.data && result.data.agents) setAgents(result.data.agents);
    }, [result.data]);

    var filtered = useMemo(function () {
      var list = agents;
      if (filter) {
        var q = filter.toLowerCase();
        list = list.filter(function (a) {
          return a.name.toLowerCase().indexOf(q) !== -1
            || (a.role && a.role.toLowerCase().indexOf(q) !== -1)
            || a.label.toLowerCase().indexOf(q) !== -1;
        });
      }
      return list.slice().sort(function (a, b) {
        if (sort === "name") return a.name.localeCompare(b.name);
        if (sort === "skills") return (b.skills_declared || 0) - (a.skills_declared || 0);
        if (sort === "cron") return b.cron_count - a.cron_count;
        return 0;
      });
    }, [agents, filter, sort]);

    if (result.loading) return React.createElement("p", { className: "text-sm text-muted-foreground py-4" }, "Loading agents\u2026");
    if (result.err) return React.createElement("p", { className: "text-sm text-red-500 py-4" }, "Error: " + (result.err.message || result.err));

    return React.createElement("div", { className: "flex flex-col gap-3" },
      React.createElement("div", { className: "flex flex-wrap items-center gap-2" },
        React.createElement(Input, {
          value: filter,
          onChange: function (e) { setFilter(e.target.value); },
          placeholder: "Filter agents\u2026",
          className: "h-8 text-sm w-48"
        }),
        React.createElement(Select, { value: sort, onValueChange: setSort },
          React.createElement(SelectOption, { value: "name" }, "Sort: Name"),
          React.createElement(SelectOption, { value: "skills" }, "Skills \u2193"),
          React.createElement(SelectOption, { value: "cron" }, "Cron \u2193")
        ),
        React.createElement("span", { className: "text-xs text-muted-foreground ml-auto" },
          filtered.length + " of " + agents.length
        )
      ),
      React.createElement("div", { className: "rounded-md border border-border divide-y divide-border" },
        filtered.map(function (a) {
          var healthy = a.healthy;
          var avatarUrl = "/api/plugins/nexus/avatar/" + a.name;
          return React.createElement("div", { key: a.name, className: "px-3 py-2.5 flex flex-wrap items-start gap-x-4 gap-y-1 hover:bg-muted/40 transition-colors" },
            React.createElement("div", { className: "w-40 shrink-0 flex items-center gap-3" },
              React.createElement("img", {
                src: avatarUrl,
                alt: a.name,
                className: "h-10 w-10 rounded-full object-cover border border-border",
                loading: "lazy",
                onError: function (e) { e.target.style.display = "none"; }
              }),
              React.createElement("div", null,
                React.createElement("p", { className: "text-sm font-mono font-medium" }, a.name),
                React.createElement(StatusDot, { color: healthy ? "green" : "red", label: healthy ? "healthy" : "issue" })
              )
            ),
            React.createElement("div", { className: "flex-1 min-w-0" },
              React.createElement("p", { className: "text-xs text-foreground truncate" }, a.role || "\u2014"),
              React.createElement("div", { className: "flex flex-wrap gap-1 mt-1" },
                (a.skills || []).slice(0, 6).map(function (s) {
                  return React.createElement(Badge, { key: s, variant: "outline", className: "text-[10px] h-5" }, s);
                }),
                (a.skills && a.skills.length > 6)
                  ? React.createElement(Badge, { variant: "secondary", className: "text-[10px] h-5" }, "+" + (a.skills.length - 6))
                  : null
              )
            ),
            React.createElement("div", { className: "text-right shrink-0" },
              React.createElement("p", { className: "text-xs text-muted-foreground" },
                (a.skills_declared || 0) + " / " + (a.skills_declared || 0) + " skills"
              ),
              React.createElement("p", { className: "text-xs text-muted-foreground" }, a.cron_count + " cron"),
              React.createElement("p", { className: "text-xs text-muted-foreground" }, a.has_soul ? "SOUL \u2713" : "SOUL \u2717")
            )
          );
        })
      )
    );
  }

  // ────────────────────────────────────────────────────────────────── routines

  function RoutinesTab() {
    var result = useJSON("/api/plugins/nexus/routines");
    var groups = (result.data && result.data.groups) || [];
    var total = (result.data && result.data.total) || 0;
    var active = (result.data && result.data.active) || 0;

    if (result.loading) return React.createElement("p", { className: "text-sm text-muted-foreground py-4" }, "Loading routines\u2026");
    if (result.err) return React.createElement("p", { className: "text-sm text-red-500 py-4" }, "Error: " + (result.err.message || result.err));

    return React.createElement("div", { className: "flex flex-col gap-4" },
      React.createElement("div", { className: "text-xs text-muted-foreground" },
        total + " jobs total \u00b7 " + active + " active \u00b7 " + (total - active) + " paused"
      ),
      groups.map(function (g) {
        return React.createElement(Card, { key: g.agent },
          React.createElement(CardHeader, { className: "py-2.5 px-3" },
            React.createElement(CardTitle, { className: "text-xs font-mono" }, g.agent)
          ),
          React.createElement(CardContent, { className: "px-3 pb-3" },
            React.createElement("div", { className: "divide-y divide-border/60 rounded-md border border-border" },
              g.jobs.map(function (j) {
                return React.createElement("div", { key: j.id, className: "px-2.5 py-2 flex flex-wrap items-center gap-2 text-xs" },
                  React.createElement(Badge, { variant: j.enabled ? "default" : "secondary", className: "h-5 text-[10px]" },
                    j.enabled ? "active" : "paused"
                  ),
                  React.createElement("span", { className: "font-medium flex-1 min-w-[120px]" }, j.name || j.id),
                  React.createElement("span", { className: "text-muted-foreground font-mono" }, j.schedule),
                  j.paused_reason && React.createElement("span", { className: "text-muted-foreground italic text-[10px] max-w-[200px] truncate" }, j.paused_reason),
                  React.createElement("span", { className: "text-muted-foreground font-mono text-[10px]" }, j.next_run_at || "")
                );
              })
            )
          )
        );
      })
    );
  }

  // ────────────────────────────────────────────────────────────────── health

  function HealthTab() {
    var result = useJSON("/api/plugins/nexus/health");
    var h = result.data || {};
    var problems = h.problems || [];

    if (result.loading) return React.createElement("p", { className: "text-sm text-muted-foreground py-4" }, "Running fidelity check\u2026");
    if (result.err) return React.createElement("p", { className: "text-sm text-red-500 py-4" }, "Error: " + (result.err.message || result.err));

    var pct = h.agents ? Math.round((h.healthy || 0) / h.agents * 100) : 0;

    return React.createElement("div", { className: "flex flex-col gap-4" },
      React.createElement("div", { className: "grid grid-cols-3 gap-3" },
        React.createElement(StatCardShiny, { label: "Agents", value: h.agents || 0 }),
        React.createElement(StatCardShiny, { label: "Healthy", value: h.healthy || 0, sub: pct + "%" }),
        React.createElement(StatCardShiny, { label: "Source", value: h.source_present ? "\u2713" : "\u2717", sub: h.project || "\u2014" })
      ),
      React.createElement("div", { className: "grid grid-cols-1 md:grid-cols-2 gap-3" },
        React.createElement(Card, null,
          React.createElement(CardHeader, { className: "py-2.5" },
            React.createElement(CardTitle, { className: "text-sm" }, "Health Score")
          ),
          React.createElement(CardContent, { className: "flex items-center gap-4" },
            React.createElement(AnimatedCircularProgressBar, { max: 100, min: 0, value: pct }),
            React.createElement("p", { className: "text-xs text-muted-foreground" },
              pct >= 95
                ? "All agents intact — SOUL + skills match the EvoNexus source manifest."
                : problems.length + " problem(s) detected. Check the list below."
            )
          )
        ),
        problems.length === 0
          ? React.createElement(Card, { className: "border-emerald-500/40" },
              React.createElement(CardContent, { className: "py-3 text-sm text-emerald-600 dark:text-emerald-400" },
                "All agents intact — SOUL + skills match the EvoNexus source manifest."
              )
            )
          : React.createElement(Card, { className: "border-red-500/40" },
              React.createElement(CardHeader, { className: "py-2.5" },
                React.createElement(CardTitle, { className: "text-sm" }, problems.length + " Problem(s)")
              ),
              React.createElement(CardContent, { className: "divide-y divide-border/60" },
                problems.map(function (p, i) {
                  return React.createElement("div", { key: i, className: "py-2 flex items-center gap-2 text-xs" },
                    React.createElement(Badge, { variant: "destructive", className: "h-5 text-[10px]" }, p.agent),
                    React.createElement("span", { className: "text-muted-foreground" }, p.issue)
                  );
                })
              )
            )
      )
    );
  }

  // ────────────────────────────────────────────────────────────────── main

  function StatusDot(props) {
    var color = props.color, label = props.label;
    var map = { green: "bg-emerald-500", red: "bg-red-500", yellow: "bg-amber-500", slate: "bg-slate-400" };
    return React.createElement("span", { className: "inline-flex items-center gap-1.5 text-xs text-muted-foreground" },
      React.createElement("span", { className: "h-2 w-2 rounded-full " + (map[color] || "bg-slate-400") }),
      label
    );
  }

  function NexusPage() {
    var ovResult = useJSON("/api/plugins/nexus/overview");
    var ov = ovResult.data || {};
    var _t = useState("agents"); var tab = _t[0]; var setTab = _t[1];

    useEffect(function () { MUI.injectStyles(); }, []);

    return React.createElement("div", { className: "flex flex-col gap-6" },
      React.createElement(Header, { ov: ov }),
      ov.agents ? React.createElement(OverviewSection, { ov: ov }) : null,
      React.createElement(Tabs, { defaultValue: "agents" },
        function (active, setActive) {
          return React.createElement(React.Fragment, null,
            React.createElement(TabsList, {},
              React.createElement(TabsTrigger, { active: active === "agents", onClick: function () { setActive("agents"); } }, "Agents (" + (ov.agents || 0) + ")"),
              React.createElement(TabsTrigger, { active: active === "routines", onClick: function () { setActive("routines"); } }, "Routines (" + (ov.cron_total || 0) + ")"),
              React.createElement(TabsTrigger, { active: active === "health", onClick: function () { setActive("health"); } }, "Health")
            ),
            active === "agents" ? React.createElement("div", { className: "mt-4" }, React.createElement(AgentsTab)) : null,
            active === "routines" ? React.createElement("div", { className: "mt-4" }, React.createElement(RoutinesTab)) : null,
            active === "health" ? React.createElement("div", { className: "mt-4" }, React.createElement(HealthTab)) : null
          );
        }
      )
    );
  }

  // ────────────────────────────────────────────────────────────────── register

  window.__HERMES_PLUGINS__.register("nexus", NexusPage);
})();
"""


def main() -> int:
    os.makedirs(DIST, exist_ok=True)

    # Read the vendored Magic UI fragment (it defines window.__MAGICUI__)
    magicui = open(MAGICUI, encoding="utf-8").read()

    out = HEADER + magicui + APP
    out_path = os.path.join(DIST, "index.js")
    open(out_path, "w", encoding="utf-8").write(out)

    size_kb = len(out) / 1024
    print(f"wrote {out_path}  ({size_kb:.1f} KB)")
    print(f"  magicui: {len(magicui)/1024:.1f} KB")
    print(f"  app:     {len(APP)/1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
