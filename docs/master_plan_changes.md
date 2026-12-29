# Changes to Master Plan 2031 in 2026

**Not in force yet.** The administration approved these changes in September 2026. The Tribune's [year-end review](https://www.tribuneindia.com/news/chandigarh/looking-back-at-2026-year-of-freehold-cheer-ramsar-glory-infrastructural-blues-for-city-beautiful) says they still await approval and gazette notification by the Union Home Ministry.

**None of this changes Sector 22.** It is in Phase I (Sectors 1 to 30), where no change to height, floor area ratio or land use was approved.

| Date | What happened |
|---|---|
| 22 May 2026 | Draft amendments notified, open for objections for 21 days |
| 29 May 2026 | Addendum to the draft. Same day, the High Court struck down the Tribune Chowk flyover and called the Master Plan's provisions mandatory |
| 10 June 2026 | Screening Committee set up to examine objections |
| 1 September 2026 | Committee report submitted |
| 17 September 2026 | Administration approved a scaled-back version |

The approved changes are listed in `data/derived/master_plan_amendments_2026.csv`, each marked approved, conditional, deferred or unchanged.

## What it could mean for the city as it stands

![Building heights today against the proposed limit, and possible extra sewage against spare treatment capacity](../outputs/height_changes.png)

**Existing buildings and house plots.** No report found says private house plots in Sectors 1 to 47 get extra height or floors. Phase I does not change at all.

The change that does reach existing homes is separate. On 16 September 2026 the Chandigarh Housing Board [approved regularising need-based alterations and allowed lifts](https://www.tribuneindia.com/news/chandigarh/chb-approves-need-based-changes-lifts-in-dwelling-units), covering about 35,000 houses and flats. Over 25,000 pending violation notices were expected to lapse. It was not checked whether this has been carried out.

**Height.** In Phase III, 90% of built land is under about 13 m (satellite estimates, 2023). Vacant group housing land there could rise to 30 m, including the parking floor, with 2.5 times the floor space (floor area ratio 1.2 to 3.0).

**Where growth lands.** Phase III is the part with the least cycle track (13% of main road length), the fewest tall trees (15%) and the least mapped park (7%).

**People.** Maloya's 178 acres at the reported 250 people per acre would hold about 44,500. [Another 361 acres](https://www.thefinancialworld.com/chandigarh-moves-to-unlock-land-for-high-rise-housing-and-bigger-factories/) of vacant and Housing Board land would hold about 90,000 at the same density. The two may overlap. Even together, about 135,000 people on top of roughly 13 lakh stays under the plan's ceiling of 16 lakh.

**Sewage.** The city told the green tribunal in 2025 that it [treats about 232 of 253.5 million litres a day](https://www.tribuneindia.com/news/chandigarh/chandigarh-ensuring-100-scientific-waste-disposal-tribunal-told), leaving about 21.5 spare on paper. At today's sewage per person, Maloya alone would use about a third of that. All the land together would use slightly more than all of it.

These are what-if sums in `data/derived/growth_scenario_2026.csv`, not forecasts. The density outside Maloya is assumed, and everything would be built over many years.

**Not known.** Residents' groups said in June that [no traffic, parking, water or sewage studies had been published](https://newswav.com/article/associations-seek-infra-review-before-implementation-of-changes-to-chandiga-A2606_layT2u). No current water supply and demand figure was found. Reports disagree on storeys: The Tribune says eight; Financial World says up to four floors with stilt parking.

**Source quality:** these details come from The Tribune's reports, [on the approval](https://www.tribuneindia.com/news/chandigarh/chandigarh-admn-clears-master-plan-2031-changes/), [explaining it](https://www.tribuneindia.com/news/chandigarh/chandigarhs-master-plan-has-just-been-rewritten-here-is-what-changed-why-and-what-it-means-for-you/) and [on the draft](https://www.tribuneindia.com/news/chandigarh/chandigarh-master-plan-rewrite-and-why-every-resident-should-know/). The official notification text was not found on chandigarh.gov.in, and no report was found of a final gazette notification or of later court action. Check the notification before relying on any figure.

The land use tables and map in this repository show the plan **before** these amendments.
