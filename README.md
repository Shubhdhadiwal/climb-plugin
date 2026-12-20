# CLIMB plugin for Claude (version 0.3.10)

## About CLIMB

CLIMB (Climate Investment Modelling and Bankability) is a free preliminary screening tool for climate and infrastructure projects. Cities often have ambitious climate action plans but struggle to translate priorities into financially viable projects. CLIMB brings project assessment, financial modelling and financing options into one accessible platform: it turns each climate idea into numbers, matches it to a suitable form of finance and packages it into documents a city can share. It is designed for urban local bodies, city officials, project developers, consultants and development practitioners, and works in four stages: Your city, Your projects, Financial results, and Dashboard and reports. CLIMB is an independent initiative by Shubh Dhadiwal. Online tool: https://bit.ly/CLIMB-cities

## What the plugin does

With this plugin, Claude fills in CLIMB for you: you pick a sector and an action from the CLIMB Library and type the size, city and country, and Claude suggests every other value with its source, works out the results with CLIMB's own formulas, compares the funding options, and hands you two files: the full CLIMB tool filled in, and a concept note in CLIMB's template.

## What it gives you

- **Fill-in forms in the chat.** Each step of CLIMB is a small form: what to do, sector, city and country; the action, its size and start year; every suggested value with its source, ready to change; the seven screening scores; the Your city form; and the results with next steps. Press ? next to any value to ask Claude about it, and the main button to run CLIMB. Where Claude can draw visuals in the chat, the forms appear there and their buttons send your answers; elsewhere they open as a page whose buttons copy your answers for you to paste.

- **Library menus.** All 17 sectors and their actions, the same as the online tool. Pick by number, or describe the project in your own words.
- **Suggested values, not questions.** Unit cost, life, upkeep, electricity price, solar output, grid emission factor, fuel factors, currency, exchange rate, discount rates and the funding options are filled in from the Library and CLIMB's defaults, in one table with the source of each. You confirm or change. You are only asked for what the Library cannot know, such as fuel saved or flood damage avoided, with easy choices.
- **Adaptation projects valued the right way.** For flood, heat, drought and other adaptation actions, CLIMB no longer asks for or shows emission factors. It asks four plain questions (the hazard, the damage in one bad event, how often it comes, and how much the project avoids) and values the project by the losses it avoids, in the results and the concept note.
- **Stress test, score and ranking in the chat.** Claude shows the stress test (physical, transition and financial risk), suggests the seven hand scores with a reason each for you to confirm, and ranks your projects.
- **Funding options that fit the project.** Options are chosen from the project's size and whether it earns money, then compared side by side: money the city pays at the start, grant, loan, interest paid, value to the city over the life, and the loan test. Claude says plainly when a loan does not make sense, for example a small rooftop solar project that the city's budget or a scheme grant can pay for.
- **The CLIMB workspace.** One HTML file with the whole CLIMB online tool inside: Your city, Your projects (all six steps, sub-components, wider benefits, GHG), the Library, Financial results with sliders, the Dashboard, the concept note, the Guide and FAQs. It opens already filled in from your chat. Change any value and the results update. It works offline and saves in your browser.
- **Concept note.** A Word file in Aptos Display with a cash flow chart, the Finance lab (NPV, IRR and DSCR explained with the project's numbers), the stress test, capital structure bars, the Urban Challenge Fund check (India), and the screening score and ranking, plus the online tool's template and wording: Executive summary, then (i) Basic information to (vii) Conclusion, with readiness, risks, funding options and programmes that may fit. Rows the city has to write say "To complete", and Claude can fill them from what you tell it. Build time and operating life are shown separately.
- **Activity defaults with sources.** For actions where the Library has a cost but not the fuel or energy used, the plugin has sourced defaults: hydrogen buses (hydrogen per km, price, bus cost, green or grey hydrogen emission factor), electric buses (km a year, diesel saved, electricity used), LED streetlights, LED lamps and pumps. Each line in the table names its source.
- **Missing values looked up, not made up.** When a value is still missing, Claude searches for an official figure, shows the source and uses it only if you agree.
- **Shared CLIMB Library (when the connector is set up).** If the CLIMB shared Library connector is added in Claude, CLIMB also suggests values that other users sent and the CLIMB team approved, marked "CLIMB shared Library". After each project Claude asks whether to send your researched values for review. The CLIMB team's connector is at `https://climb-mk61.onrender.com/mcp`: in claude.ai add it as a custom connector in the connectors settings; in Claude Code the plugin adds it for you. It runs on a free server that sleeps when unused, so the first request after a quiet spell can take about a minute.
- **My Library, filled as you go.** Every value you give or Claude researches for a project (a local unit cost, a factor, a new action, an adaptation project's flood damage and how often it comes) is saved automatically, with its source, in a file called `my_library.json`, and CLIMB uses it first next time. Costs and amounts are saved against the action, prices and factors against the country, and local figures such as flood damage against the city, so they are not reused for another city. The Your city form can be kept too, so a city's profile is filled in next time. You can remove any entry. Claude does not retrain itself: in claude.ai, attach `my_library.json` to your next chat or keep it in a Project; in Claude Code it is kept in `~/.climb` automatically. You can share the file with colleagues.
- **Timing and discount rate shown.** The table shows the start year, whether the project is short, medium or long term, the build time and the operating life separately, and the discount rate. Claude asks you once whether to keep these or use your city's or lender's rate.
- **Your city form in the chat.** The city profile, municipal finances, services and climate data fields are shown as tables. Claude fills what it can find from public sources (census, the municipal budget, the national weather service, climate projections), with the source of each, you confirm, and the same values fill the Your city tab of the workspace.
- It works for a city in any country: the country sets the currency, exchange rate and grid factor from the Library.

## How it feels in a chat

Type **climb** or **start**. Claude replies as Disha, the CLIMB guide, and shows the first form: what you want to do, the sector, the city and the country. Then come the action and its size, the suggested values with their sources (change any you know better, or press ? to ask Claude), the results with the funding comparison, the screening scores, and finally the CLIMB workspace and the concept note. Claude cannot start a chat by itself, so you always send the first message, but one word is enough.

## How to install

**claude.ai, the Claude desktop app and Cowork**
1. Download `climb-plugin.zip` from the [latest release](https://github.com/Shubhdhadiwal/climb-plugin/releases/latest) of this repository. Do not unzip it.
2. In Claude, open **Customize**, then **Plugins**, press **Add**, then **Upload plugin**, and pick the zip. If you have an older version, remove it first.
3. Check that **Code execution and file creation** is on in **Settings > Capabilities**. CLIMB needs it to run its calculation and make the files.
4. On a Team or Enterprise plan, your admin may need to allow uploaded plugins first.

**Claude Code**
- `claude plugin marketplace add Shubhdhadiwal/climb-plugin`, then `claude plugin install climb-cities@climb-cities`. Run `claude plugin marketplace update climb-cities` to get new versions.
- If you installed an earlier version called `climb`, remove it first: `claude plugin uninstall climb@climb-cities`.

**Only a skill upload?** If your Claude shows Skills but not Plugins under Customize, upload `climb-skill.zip` from the same release under Skills instead. It holds the same skill.

## What the plugin runs and sends

- **Scripts.** The skill runs its own Python scripts in `skills/climb/scripts/` (and `concept_note.js` with Node.js) in Claude's code environment, to work out the results and make the files. They read only the plugin's files and the project files you give them, install nothing and contact no website.
- **Files it makes.** The CLIMB workspace (an HTML file), the concept note (a Word file) and `my_library.json` stay with you. In Claude Code, My Library is kept in `~/.climb` on your computer.
- **The workspace page.** It works offline and saves your work in your own browser. It loads its fonts from Google Fonts, and its PDF and Excel export buttons load a library from cdnjs.cloudflare.com or cdn.jsdelivr.net, so those need a connection. Links in it (sources, programmes, the developer's LinkedIn page) open only when you press them.
- **The shared Library connector.** The plugin adds one remote connector, `https://climb-mk61.onrender.com/mcp`, run by the CLIMB team. Three of its tools only read the shared Library (the words you search for, and the country, action and city you ask about, are sent to look up values). The fourth, `contribute_values`, sends one project's researched or typed values (value, unit, currency, the action, the city and the source you gave, without the project name) to the CLIMB team for review. Claude asks you first, once per project, and nothing is sent if you say no.
- **Searches.** When a value is missing, Claude may search the web for an official figure, using Claude's own web search. It shows you the source and uses the figure only if you agree.

## Privacy

The plugin collects no personal data. What the shared Library connector keeps, where, for how long, and how to ask for something to be removed is in [PRIVACY.md](PRIVACY.md).

## Support

Questions, problems and requests to remove a shared value: open an issue at https://github.com/Shubhdhadiwal/climb-plugin/issues.

## Checked

- The calculation was checked against all 43 values on the Check sheet of the CLIMB offline workbook, and the workbook recalculated in LibreOffice for 308 of 308 values across four projects. This public copy checks itself against a made-up sample town instead (`python3 skills/climb/scripts/climb_model.py --check`), because the workbook's own example uses a city's draft figures.
- The Python calculation and the CLIMB tool inside the workspace give the same figures (134 of 138 values across six test projects; of the other four, two are labels, one is an edge case where a loan runs longer than the project's life, and one is the small-project funding pick described below, where the calculation script also prints CLIMB's original pick for checking).
- The concept note is written by the CLIMB tool's own code, so its wording and figures are the online tool's.

## Honest limits

- The workspace is a copy of the online CLIMB tool as of **17 December 2026** (with the Finance lab, stress test, capital structure, Urban Challenge Fund check, wastewater helper and Disha, who answers from the Guidebook in this copy). Later changes to the online tool are not in it. The developer's email address was taken out of it; the contact page points to LinkedIn.
- Two changes from the online tool, from testing: for a project under about 250,000 USD, the most suitable funding option prefers one with no loan; and the concept note's duration row shows build time and operating life separately.
- The workspace's PDF and Excel export buttons load a library from the internet, so they need a connection. Everything else works offline.
- The concept note file needs Node.js where Claude runs (it is there in Claude's code execution). Without it, use the Concept note button in the workspace.
- The Library (actions, unit costs, finance options, grid factors, exchange rates) was copied on 16 December 2026. Unit costs are indicative benchmarks, not local tender rates; prices from one country are rough for another.
- Results are screening-level only. CLIMB does not replace a detailed project report, a full financial appraisal or a lender's due diligence.
- Claude does not learn by itself between chats. What you add is kept only in your own `my_library.json`, which you carry from chat to chat in claude.ai. It grows for you (and anyone you give the file to). Values reach the shared Library, for every CLIMB user, only through the connector, only when you agree, and only after the CLIMB team reviews them.
- In the workspace, an adaptation project's greenhouse gas fields are still on the tool's step 5, left empty. The results, the funding comparison and the concept note value it by the losses it avoids.
- Hydrogen bus figures are early benchmarks from Indian and European pilots; replace them with your own quotes when you have them.
- CLIMB is an independent project. It is not made or endorsed by Anthropic.

## What is inside

- `skills/climb/SKILL.md`: how Claude guides you.
- `skills/climb/scripts/`: `suggest.py` (suggested values and funding options), `climb_model.py` (the calculation and funding comparison), `climb_workspace.py` (the CLIMB workspace), `concept_note.js` (the concept note), `lookup.py` (Library menus and search), `helpers.py` (activity defaults), `mylib.py` (My Library), `city_profile.py` (the Your city form).
- `skills/climb/assets/climb_tool/`: the CLIMB tool page used for the workspace, cut into plain text parts under 256 KB that `climb_workspace.py` joins. `results_template.html`: a quick one-page results view (`climb_model.py --html`).
- `skills/climb/references/`: inputs and sources, formulas, funding options, factors, the Guidebook and the Library files.
- `skills/climb/examples/`: the workbook's check values, used only for testing.

For early screening and education only. Not financial, investment or legal advice. Funding options are illustrative and are not funding commitments.

CLIMB © 2026 Shubh Dhadiwal. Licensed CC BY 4.0 (see LICENSE).
