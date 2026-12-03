# PITT dispatch assistant: evaluation transcripts

## Call 262923405: High risk, patient was late

**Call record**

```json
{
 "call_number": "262923405",
 "received": "2026-10-19 22:16:59-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "2",
 "initial_priority_note": "First rated priority 2 (less urgent), then upgraded to priority 3. Upgraded calls are a known delay factor.",
 "neighborhood": "Outer Mission",
 "zipcode": "94112",
 "hour": 22,
 "day_of_week": "Monday",
 "calls_in_last_hour": 8,
 "ambulances_busy": 13,
 "km_to_nearest_station": 0.76,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "262923405"}`

```json
{
 "call_number": "262923405",
 "risk_score_percent": 82.4,
 "alert_cutoff_percent": 49.5,
 "alert": true,
 "riskier_than_percent_of_2025_calls": 98,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Outer Mission", "hour": 22}`

```json
{
 "neighborhood": "Outer Mission",
 "neighborhood_late_percent": 49,
 "neighborhood_calls_2022_2024": 2631,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 22,
 "late_percent_at_this_hour": 54,
 "calls_at_this_hour_2022_2024": 104,
 "simple_rule_would_alert": true
}
```

**Tool** `search_guidance` input `{"query": "alert policy when PITT alert is true: send backup early"}`

```json
{
 "query": "alert policy when PITT alert is true: send backup early",
 "passages": [
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  },
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 82.4% (alert cut-off 49.5%)
WHY:
- PITT gives this call an alert, and its risk is higher than that of 98% of 2025 calls.
- Outer Mission ambulances were late on 49% of calls in 2022–2024, against 35% citywide. At 22:00 they were late on 54%.
POLICY: Alert policy: When there is an alert, consider sending backup early, such as the nearest fire engine with medical staff.
NOTE: PITT predicts risk. It does not show that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: True. What happened: patient waited 17.3 minutes.

## Call 262921227: High risk, patient was late

**Call record**

```json
{
 "call_number": "262921227",
 "received": "2026-10-19 10:41:00-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "2",
 "initial_priority_note": "First rated priority 2 (less urgent), then upgraded to priority 3. Upgraded calls are a known delay factor.",
 "neighborhood": "Lincoln Park",
 "zipcode": "94121",
 "hour": 10,
 "day_of_week": "Monday",
 "calls_in_last_hour": 23,
 "ambulances_busy": 28,
 "km_to_nearest_station": 0.39,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "262921227"}`

```json
{
 "call_number": "262921227",
 "risk_score_percent": 86.4,
 "alert_cutoff_percent": 49.5,
 "alert": true,
 "riskier_than_percent_of_2025_calls": 99,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Lincoln Park", "hour": 10}`

```json
{
 "neighborhood": "Lincoln Park",
 "neighborhood_late_percent": 65,
 "neighborhood_calls_2022_2024": 69,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "small_sample_warning": "Only 69 calls in this neighbourhood in 2022-2024. Its late rates are unreliable.",
 "hour": 10,
 "late_percent_at_this_hour": 100,
 "calls_at_this_hour_2022_2024": 7,
 "simple_rule_would_alert": true
}
```

**Tool** `search_guidance` input `{"query": "alert policy: what to do when a call has an alert"}`

```json
{
 "query": "alert policy: what to do when a call has an alert",
 "passages": [
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  },
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 86.4% (alert cut-off 49.5%)
WHY:
- The risk score is well above the alert cut-off, so the call gets an alert.
- PITT rates this call riskier than 99% of 2025 calls.
POLICY: Alert policy: An alert means the dispatcher should consider sending backup early, such as the nearest fire engine with medical staff.
NOTE: Lincoln Park has few past calls (69), so its local late rates are unreliable and I did not use them. PITT shows risk, not that backup shortens the wait, so the decision is yours.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: True. What happened: patient waited 17.2 minutes.

## Call 261123031: High risk, patient was on time (false alarm)

**Call record**

```json
{
 "call_number": "261123031",
 "received": "2026-04-22 18:16:00-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Excelsior",
 "zipcode": "94134",
 "hour": 18,
 "day_of_week": "Wednesday",
 "calls_in_last_hour": 24,
 "ambulances_busy": 23,
 "km_to_nearest_station": 0.05,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": true
}
```

**Tool** `get_risk_score` input `{"call_number": "261123031"}`

```json
{
 "call_number": "261123031",
 "risk_score_percent": 62.2,
 "alert_cutoff_percent": 49.5,
 "alert": true,
 "riskier_than_percent_of_2025_calls": 90,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Excelsior", "hour": 18}`

```json
{
 "neighborhood": "Excelsior",
 "neighborhood_late_percent": 52,
 "neighborhood_calls_2022_2024": 3688,
 "citywide_late_percent": 35,
 "slow_area": true,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 18,
 "late_percent_at_this_hour": 53,
 "calls_at_this_hour_2022_2024": 199,
 "simple_rule_would_alert": true
}
```

**Tool** `search_guidance` input `{"query": "alert policy: what to do when a call has an alert"}`

```json
{
 "query": "alert policy: what to do when a call has an alert",
 "passages": [
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  },
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 62.2% (alert cut-off 49.5%)
WHY:
- The risk score is above the alert cut-off, which puts this call among the riskiest 20% of calls.
- In 2022-2024, 52% of Excelsior calls were late, against 35% citywide, and 53% of calls at 18:00 were late.
POLICY: Alert policy: An alert means the dispatcher should consider sending backup early, such as the nearest fire engine with medical staff.
NOTE: PITT predicts risk but does not show that backup shortens the wait, so the decision is yours.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: True. What happened: patient waited 7.3 minutes.

## Call 260502420: High risk, patient was on time (false alarm)

**Call record**

```json
{
 "call_number": "260502420",
 "received": "2026-02-19 16:20:12-08:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "2",
 "initial_priority_note": "First rated priority 2 (less urgent), then upgraded to priority 3. Upgraded calls are a known delay factor.",
 "neighborhood": "Pacific Heights",
 "zipcode": "94115",
 "hour": 16,
 "day_of_week": "Thursday",
 "calls_in_last_hour": 21,
 "ambulances_busy": 29,
 "km_to_nearest_station": 0.76,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260502420"}`

```json
{
 "call_number": "260502420",
 "risk_score_percent": 74.0,
 "alert_cutoff_percent": 49.5,
 "alert": true,
 "riskier_than_percent_of_2025_calls": 96,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Pacific Heights", "hour": 16}`

```json
{
 "neighborhood": "Pacific Heights",
 "neighborhood_late_percent": 30,
 "neighborhood_calls_2022_2024": 2531,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 16,
 "late_percent_at_this_hour": 37,
 "calls_at_this_hour_2022_2024": 141,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "alert policy: what to do when a call has an alert"}`

```json
{
 "query": "alert policy: what to do when a call has an alert",
 "passages": [
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  },
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 74% (alert cut-off 49.5%)
WHY:
- The risk score is well above the cut-off, and this call is riskier than 96% of 2025 calls.
- Pacific Heights is not a slow area, and a simple neighbourhood-and-time rule would not alert. This alert comes from PITT's wider view of the call, not from the area's history.
POLICY: Alert policy: An alert means the dispatcher should consider sending backup early, such as the nearest fire engine with medical staff.
NOTE: PITT estimates risk but does not show that backup shortens the wait, so the dispatcher makes the final decision.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: True. What happened: patient waited 9.0 minutes.

## Call 260241733: Just above the alert cut-off

**Call record**

```json
{
 "call_number": "260241733",
 "received": "2026-01-24 13:59:54-08:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Sunset/Parkside",
 "zipcode": "94122",
 "hour": 13,
 "day_of_week": "Saturday",
 "calls_in_last_hour": 23,
 "ambulances_busy": 27,
 "km_to_nearest_station": 1.26,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260241733"}`

```json
{
 "call_number": "260241733",
 "risk_score_percent": 49.6,
 "alert_cutoff_percent": 49.5,
 "alert": true,
 "riskier_than_percent_of_2025_calls": 80,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Sunset/Parkside", "hour": 13}`

```json
{
 "neighborhood": "Sunset/Parkside",
 "neighborhood_late_percent": 55,
 "neighborhood_calls_2022_2024": 6254,
 "citywide_late_percent": 35,
 "slow_area": true,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 13,
 "late_percent_at_this_hour": 56,
 "calls_at_this_hour_2022_2024": 353,
 "simple_rule_would_alert": true
}
```

**Tool** `search_guidance` input `{"query": "alert policy: what to do when PITT raises an alert"}`

```json
{
 "query": "alert policy: what to do when PITT raises an alert",
 "passages": [
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  },
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 49.6% (alert cut-off 49.5%)
WHY:
- The score is just above the cut-off, which puts this call in the riskiest 20% of 2025 calls.
- Sunset/Parkside is a slow area: 55% of its 2022-2024 calls were late, and 56% at 13:00, against 35% citywide.
POLICY: Alert policy: An alert means the dispatcher should consider sending backup early, such as the nearest fire engine with medical staff.
NOTE: The score is only 0.1 points over the cut-off, and PITT predicts risk without showing that backup shortens the wait, so the decision stays with the dispatcher.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: True. What happened: patient waited 10.2 minutes.

## Call 260572191: Just below the alert cut-off

**Call record**

```json
{
 "call_number": "260572191",
 "received": "2026-02-26 14:55:22-08:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Financial District/South Beach",
 "zipcode": "94105",
 "hour": 14,
 "day_of_week": "Thursday",
 "calls_in_last_hour": 30,
 "ambulances_busy": 26,
 "km_to_nearest_station": 0.46,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260572191"}`

```json
{
 "call_number": "260572191",
 "risk_score_percent": 48.7,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 79,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Financial District/South Beach", "hour": 14}`

```json
{
 "neighborhood": "Financial District/South Beach",
 "neighborhood_late_percent": 36,
 "neighborhood_calls_2022_2024": 9209,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 14,
 "late_percent_at_this_hour": 33,
 "calls_at_this_hour_2022_2024": 507,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "policy for calls without an alert, standard dispatch"}`

```json
{
 "query": "policy for calls without an alert, standard dispatch",
 "passages": [
  {
   "document": "Alert policy",
   "section": "Calls without an alert",
   "text": "A call below the cut-off gets the standard response. A score below the cut-off does not mean the patient will be on time. It means the call is outside the riskiest 20%."
  },
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 48.7% (alert cut-off 49.5%)
WHY:
- The risk score is just under the alert cut-off, so this call has no alert.
- Financial District/South Beach is not a slow area. Its late rate is 36%, against 35% for the whole city.
POLICY: Alert policy: A call below the cut-off gets the standard response.
NOTE: A score below the cut-off does not mean the patient will be on time. It only means the call is outside the riskiest 20%, and the dispatcher makes the final decision.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: True. What happened: patient waited 6.0 minutes.

## Call 260393487: No alert, slow area, patient was late

**Call record**

```json
{
 "call_number": "260393487",
 "received": "2026-02-08 22:16:03-08:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Outer Richmond",
 "zipcode": "94121",
 "hour": 22,
 "day_of_week": "Sunday",
 "calls_in_last_hour": 11,
 "ambulances_busy": 21,
 "km_to_nearest_station": 0.6,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260393487"}`

```json
{
 "call_number": "260393487",
 "risk_score_percent": 43.4,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 73,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Outer Richmond", "hour": 22}`

```json
{
 "neighborhood": "Outer Richmond",
 "neighborhood_late_percent": 51,
 "neighborhood_calls_2022_2024": 3606,
 "citywide_late_percent": 35,
 "slow_area": true,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 22,
 "late_percent_at_this_hour": 41,
 "calls_at_this_hour_2022_2024": 146,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "equity floor for slow-area calls with no alert"}`

```json
{
 "query": "equity floor for slow-area calls with no alert",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "What a slow area is",
   "text": "A slow area is a neighbourhood where half or more of 2022 to 2024 calls were late. Examples are Bayview Hunters Point, Visitacion Valley, Lakeshore, Excelsior and Sunset/Parkside. Several of these areas are lower-income or historically Black communities."
  },
  {
   "document": "Equity floor for slow areas",
   "section": "The proposed floor",
   "text": "The team recommends piloting PITT with a floor: guarantee a share of alerts in slow areas, and let PITT rank the rest. The floor policy is untested and its size has not been set. Until it is set, a call from a slow area that does not get a PITT alert should be flagged for dispatcher review instead of being treated as low risk."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 43.4% (alert cut-off 49.5%)
WHY:
- PITT gave no alert, because the risk is below the cut-off.
- Outer Richmond is a slow area. 51% of its 2022–2024 calls were late, against 35% citywide.
POLICY: Equity floor for slow areas: Until the floor is set, flag a slow-area call that has no PITT alert for dispatcher review. Don't treat it as low risk.
NOTE: PITT predicts risk. It doesn't show that backup shortens the wait, so the dispatcher decides whether to send backup early.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: True. What happened: patient waited 10.9 minutes.

## Call 261000543: No alert, slow area, patient was late

**Call record**

```json
{
 "call_number": "261000543",
 "received": "2026-04-10 07:06:59-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Sunset/Parkside",
 "zipcode": "94116",
 "hour": 7,
 "day_of_week": "Friday",
 "calls_in_last_hour": 11,
 "ambulances_busy": 12,
 "km_to_nearest_station": 0.33,
 "is_raining": true,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "261000543"}`

```json
{
 "call_number": "261000543",
 "risk_score_percent": 39.3,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 67,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Sunset/Parkside", "hour": 7}`

```json
{
 "neighborhood": "Sunset/Parkside",
 "neighborhood_late_percent": 55,
 "neighborhood_calls_2022_2024": 6254,
 "citywide_late_percent": 35,
 "slow_area": true,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 7,
 "late_percent_at_this_hour": 53,
 "calls_at_this_hour_2022_2024": 190,
 "simple_rule_would_alert": true
}
```

**Tool** `search_guidance` input `{"query": "equity floor for slow areas when no alert"}`

```json
{
 "query": "equity floor for slow areas when no alert",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "Why slow areas need attention",
   "text": "PITT is more selective than a neighbourhood-and-time rule. In slow areas PITT flagged 76% of late patients in 2026, against 91% for the rule. The rule reaches 91% by alerting on 89% of calls there. PITT moves some alerts from slow areas to risky calls elsewhere in the city."
  },
  {
   "document": "Equity floor for slow areas",
   "section": "The proposed floor",
   "text": "The team recommends piloting PITT with a floor: guarantee a share of alerts in slow areas, and let PITT rank the rest. The floor policy is untested and its size has not been set. Until it is set, a call from a slow area that does not get a PITT alert should be flagged for dispatcher review instead of being treated as low risk."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 39.3% (alert cut-off 49.5%)
WHY:
- The score is below the alert cut-off, so PITT gives no alert.
- Sunset/Parkside is a slow area: 55% of its calls in 2022-2024 were late, against 35% citywide, and 53% were late at 7am.
POLICY: Equity floor for slow areas: A slow-area call with no PITT alert should be flagged for dispatcher review, not treated as low risk.
NOTE: The floor policy is untested and its size isn't set, and PITT predicts risk but doesn't show that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: True. What happened: patient waited 11.6 minutes.

## Call 260392973: No alert, slow area, patient was on time

**Call record**

```json
{
 "call_number": "260392973",
 "received": "2026-02-08 19:03:07-08:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Sunset/Parkside",
 "zipcode": "94116",
 "hour": 19,
 "day_of_week": "Sunday",
 "calls_in_last_hour": 16,
 "ambulances_busy": 21,
 "km_to_nearest_station": 0.34,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260392973"}`

```json
{
 "call_number": "260392973",
 "risk_score_percent": 44.8,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 75,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Sunset/Parkside", "hour": 19}`

```json
{
 "neighborhood": "Sunset/Parkside",
 "neighborhood_late_percent": 55,
 "neighborhood_calls_2022_2024": 6254,
 "citywide_late_percent": 35,
 "slow_area": true,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 19,
 "late_percent_at_this_hour": 47,
 "calls_at_this_hour_2022_2024": 309,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "equity floor for slow-area calls with no alert"}`

```json
{
 "query": "equity floor for slow-area calls with no alert",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "What a slow area is",
   "text": "A slow area is a neighbourhood where half or more of 2022 to 2024 calls were late. Examples are Bayview Hunters Point, Visitacion Valley, Lakeshore, Excelsior and Sunset/Parkside. Several of these areas are lower-income or historically Black communities."
  },
  {
   "document": "Equity floor for slow areas",
   "section": "The proposed floor",
   "text": "The team recommends piloting PITT with a floor: guarantee a share of alerts in slow areas, and let PITT rank the rest. The floor policy is untested and its size has not been set. Until it is set, a call from a slow area that does not get a PITT alert should be flagged for dispatcher review instead of being treated as low risk."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 44.8% (alert cut-off 49.5%)
WHY:
- PITT did not alert on this call because its score is below the cut-off, but the score is close to it.
- Sunset/Parkside is a slow area: 55% of its 2022–2024 calls were late, against 35% citywide.
POLICY: Equity floor for slow areas: Until the floor is set, a slow-area call with no PITT alert should be flagged for dispatcher review and not treated as low risk.
NOTE: PITT predicts risk and doesn't show that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: True. What happened: patient waited 6.2 minutes.

## Call 262341263: Low risk, patient was on time

**Call record**

```json
{
 "call_number": "262341263",
 "received": "2026-08-22 11:49:05-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "E",
 "initial_priority_note": "Initial code 'E' is a dispatch code the team did not interpret. The final priority is 3.",
 "neighborhood": "Tenderloin",
 "zipcode": "94109",
 "hour": 11,
 "day_of_week": "Saturday",
 "calls_in_last_hour": 19,
 "ambulances_busy": 16,
 "km_to_nearest_station": 0.12,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "262341263"}`

```json
{
 "call_number": "262341263",
 "risk_score_percent": 9.6,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 0,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Tenderloin", "hour": 11}`

```json
{
 "neighborhood": "Tenderloin",
 "neighborhood_late_percent": 23,
 "neighborhood_calls_2022_2024": 26826,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 11,
 "late_percent_at_this_hour": 25,
 "calls_at_this_hour_2022_2024": 1514,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "slow area call with no alert: equity floor review"}`

```json
{
 "query": "slow area call with no alert: equity floor review",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "The proposed floor",
   "text": "The team recommends piloting PITT with a floor: guarantee a share of alerts in slow areas, and let PITT rank the rest. The floor policy is untested and its size has not been set. Until it is set, a call from a slow area that does not get a PITT alert should be flagged for dispatcher review instead of being treated as low risk."
  },
  {
   "document": "Equity floor for slow areas",
   "section": "What a slow area is",
   "text": "A slow area is a neighbourhood where half or more of 2022 to 2024 calls were late. Examples are Bayview Hunters Point, Visitacion Valley, Lakeshore, Excelsior and Sunset/Parkside. Several of these areas are lower-income or historically Black communities."
  }
 ]
}
```

**Tool** `search_guidance` input `{"query": "alert policy: what to do for a call with no alert"}`

```json
{
 "query": "alert policy: what to do for a call with no alert",
 "passages": [
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  },
  {
   "document": "Alert policy",
   "section": "When a call gets an alert",
   "text": "The riskiest 20% of calls get an alert. In practice this means a risk score at or above the frozen cut-off of 0.495, which was set on 2025 calls. This is about 29 alerts a day, roughly one extra backup decision an hour."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 9.6% (alert cut-off 49.5%)
WHY:
- The risk score is well below the cut-off, so PITT gives no alert for this call.
- Tenderloin is not a slow area. Past late rates are 23% for the neighbourhood and 25% at this hour, both below the citywide 35%.
POLICY: Alert policy: Only calls at or above the cut-off get an alert, and the dispatcher decides on any backup.
NOTE: PITT estimates risk and does not show that backup shortens the wait, so the dispatcher's judgement and protocol still apply.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: True. What happened: patient waited 6.8 minutes.

## Call 260843271: Low risk, patient was on time

**Call record**

```json
{
 "call_number": "260843271",
 "received": "2026-03-25 19:49:42-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Tenderloin",
 "zipcode": "94109",
 "hour": 19,
 "day_of_week": "Wednesday",
 "calls_in_last_hour": 19,
 "ambulances_busy": 16,
 "km_to_nearest_station": 0.09,
 "is_raining": false,
 "is_holiday": false,
 "giants_home_game": true
}
```

**Tool** `get_risk_score` input `{"call_number": "260843271"}`

```json
{
 "call_number": "260843271",
 "risk_score_percent": 16.9,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 10,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Tenderloin", "hour": 19}`

```json
{
 "neighborhood": "Tenderloin",
 "neighborhood_late_percent": 23,
 "neighborhood_calls_2022_2024": 26826,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 19,
 "late_percent_at_this_hour": 18,
 "calls_at_this_hour_2022_2024": 1157,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "policy for calls without an alert, standard dispatch"}`

```json
{
 "query": "policy for calls without an alert, standard dispatch",
 "passages": [
  {
   "document": "Alert policy",
   "section": "Calls without an alert",
   "text": "A call below the cut-off gets the standard response. A score below the cut-off does not mean the patient will be on time. It means the call is outside the riskiest 20%."
  },
  {
   "document": "Alert policy",
   "section": "What an alert means for dispatch",
   "text": "An alert means dispatch should consider sending backup early, for example the nearest fire engine with medical staff. The dispatcher makes the decision. PITT is advice and does not replace dispatcher judgement or protocol."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 16.9% (alert cut-off 49.5%)
WHY:
- The risk score is well below the cut-off, so this call is not among the riskiest 20%.
- The Tenderloin is not a slow area. At 7 pm, 18% of past calls there were late, compared with 35% citywide.
POLICY: Alert policy: A call below the cut-off gets the standard response.
NOTE: A low score doesn't guarantee an on-time arrival, and the dispatcher makes the final decision.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: True. What happened: patient waited 4.5 minutes.

## Call 260902934: Low risk, patient was late (missed)

**Call record**

```json
{
 "call_number": "260902934",
 "received": "2026-03-31 19:38:08-07:00",
 "final_priority": "3 (emergency)",
 "initial_priority": "3",
 "initial_priority_note": "Rated priority 3 (emergency) from the start.",
 "neighborhood": "Mission",
 "zipcode": "94110",
 "hour": 19,
 "day_of_week": "Tuesday",
 "calls_in_last_hour": 12,
 "ambulances_busy": 16,
 "km_to_nearest_station": 0.75,
 "is_raining": true,
 "is_holiday": false,
 "giants_home_game": false
}
```

**Tool** `get_risk_score` input `{"call_number": "260902934"}`

```json
{
 "call_number": "260902934",
 "risk_score_percent": 14.2,
 "alert_cutoff_percent": 49.5,
 "alert": false,
 "riskier_than_percent_of_2025_calls": 3,
 "meaning": "risk_score_percent is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call. alert is true for the riskiest 20% of calls."
}
```

**Tool** `get_area_history` input `{"neighborhood": "Mission", "hour": 19}`

```json
{
 "neighborhood": "Mission",
 "neighborhood_late_percent": 23,
 "neighborhood_calls_2022_2024": 13883,
 "citywide_late_percent": 35,
 "slow_area": false,
 "slow_area_definition": "half or more of 2022-2024 calls in the neighbourhood were late",
 "hour": 19,
 "late_percent_at_this_hour": 21,
 "calls_at_this_hour_2022_2024": 705,
 "simple_rule_would_alert": false
}
```

**Tool** `search_guidance` input `{"query": "policy for calls without an alert in a neighbourhood that is not a slow area"}`

```json
{
 "query": "policy for calls without an alert in a neighbourhood that is not a slow area",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "What a slow area is",
   "text": "A slow area is a neighbourhood where half or more of 2022 to 2024 calls were late. Examples are Bayview Hunters Point, Visitacion Valley, Lakeshore, Excelsior and Sunset/Parkside. Several of these areas are lower-income or historically Black communities."
  },
  {
   "document": "Alert policy",
   "section": "Calls without an alert",
   "text": "A call below the cut-off gets the standard response. A score below the cut-off does not mean the patient will be on time. It means the call is outside the riskiest 20%."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 14.2% (alert cut-off 49.5%)
WHY:
- The risk score is well below the cut-off, so there is no alert. This call is riskier than only 3% of 2025 calls.
- The Mission is not a slow area. Its late rate is 23%, and 21% at 7 pm, against 35% citywide.
POLICY: Alert policy: A call below the cut-off gets the standard response.
NOTE: A low score does not mean the patient will be on time, so the dispatcher should still use their own judgment.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: True. What happened: patient waited 51.2 minutes.
