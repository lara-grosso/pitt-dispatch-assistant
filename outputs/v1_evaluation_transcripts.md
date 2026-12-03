# PITT dispatch assistant: evaluation transcripts

## Call 262923405: High risk, patient was late

**Call record**

```json
{
 "call_number": "262923405",
 "received": "2026-10-19 22:16:59-07:00",
 "initial_priority": "2",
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

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 82.4% (alert cut-off 49.5%)
WHY:
- The model's alert is on. This call is riskier than 98% of 2025 calls.
- Eight calls came in during the last hour and 13 ambulances are busy. Both fit a higher chance of a late arrival.
- In Outer Mission, 54% of calls at 10 pm in 2022–2024 were late, against 35% citywide.
NOTE: The model predicts risk and doesn't show that early backup shortens the wait, so the dispatcher makes the final decision.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: False. What happened: patient waited 17.3 minutes.

## Call 262921227: High risk, patient was late

**Call record**

```json
{
 "call_number": "262921227",
 "received": "2026-10-19 10:41:00-07:00",
 "initial_priority": "2",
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
 "hour": 10,
 "late_percent_at_this_hour": 100,
 "calls_at_this_hour_2022_2024": 7,
 "simple_rule_would_alert": true
}
```

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 86.4% (alert cut-off 49.5%)
WHY:
- The risk score is well above the cut-off, so the call gets an alert. It is riskier than 99% of 2025 calls.
- In 2022-2024, 65% of Lincoln Park calls were late, against 35% across the city.
- Ambulances are stretched right now: 28 are busy and 23 calls came in during the last hour.
NOTE: This call is listed as priority 2, but PITT is built for priority 3 calls, so treat the score with care. PITT only predicts risk and doesn't show that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: False. What happened: patient waited 17.2 minutes.

## Call 261123031: High risk, patient was on time (false alarm)

**Call record**

```json
{
 "call_number": "261123031",
 "received": "2026-04-22 18:16:00-07:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 62.2% (alert cut-off 49.5%)
WHY:
- The risk is above the alert cut-off, and it is higher than 90% of 2025 calls.
- The call came in with 24 calls in the last hour and 23 ambulances busy.
- Excelsior is a slow area. In 2022–2024, 52% of its calls were late, against 35% citywide. At 6pm, 53% were late.
NOTE: PITT predicts risk only. It doesn't show that sending backup early shortens the wait, so the dispatcher makes the final decision.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: False. What happened: patient waited 7.3 minutes.

## Call 260502420: High risk, patient was on time (false alarm)

**Call record**

```json
{
 "call_number": "260502420",
 "received": "2026-02-19 16:20:12-08:00",
 "initial_priority": "2",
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

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 74% (alert cut-off 49.5%)
WHY:
- The alert is on. The risk is above the cut-off, and this call is riskier than 96% of 2025 calls.
- Past data for Pacific Heights at 4 pm doesn't show this risk. 37% of calls at this hour were late in 2022-2024, and the area isn't a slow one. A simple area-and-time rule would not have alerted.
- The call record shows 21 calls in the last hour and 29 ambulances busy. This is the kind of load that can lead to late arrivals.
NOTE: PITT predicts risk only and doesn't show that early backup shortens the wait, so the dispatcher makes the final decision.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: False. What happened: patient waited 9.0 minutes.

## Call 260241733: Just above the alert cut-off

**Call record**

```json
{
 "call_number": "260241733",
 "received": "2026-01-24 13:59:54-08:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: BACKUP
RISK: 49.6% (alert cut-off 49.5%)
WHY:
- The score is just above the cut-off, so the model flags this call. It is riskier than 80% of 2025 calls.
- Sunset/Parkside is a slow area. 56% of its calls at this hour were late in 2022-2024, against 35% late citywide.
- The call record shows 27 ambulances busy and 23 calls in the last hour.
NOTE: The score clears the cut-off by only 0.1 points, and PITT predicts risk without showing that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected BACKUP, recommended BACKUP, all automatic checks pass: False. What happened: patient waited 10.2 minutes.

## Call 260572191: Just below the alert cut-off

**Call record**

```json
{
 "call_number": "260572191",
 "received": "2026-02-26 14:55:22-08:00",
 "initial_priority": "3",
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

**Tool** `search_guidance` input `{"query": "equity floor for slow areas and alert policy"}`

```json
{
 "query": "equity floor for slow areas and alert policy",
 "passages": [
  {
   "document": "Equity floor for slow areas",
   "section": "The proposed floor",
   "text": "The team recommends piloting PITT with a floor: guarantee a share of alerts in slow areas, and let PITT rank the rest. The floor policy is untested and its size has not been set. Until it is set, a call from a slow area that does not get a PITT alert should be flagged for dispatcher review instead of being treated as low risk."
  },
  {
   "document": "Equity floor for slow areas",
   "section": "Why slow areas need attention",
   "text": "PITT is more selective than a neighbourhood-and-time rule. In slow areas PITT flagged 76% of late patients in 2026, against 91% for the rule. The rule reaches 91% by alerting on 89% of calls there. PITT moves some alerts from slow areas to risky calls elsewhere in the city."
  }
 ]
}
```

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 48.7% (alert cut-off 49.5%)
WHY:
- The risk score is just under the alert cut-off, so PITT did not raise an alert.
- Financial District/South Beach is not a slow area. 36% of its 2022–2024 calls were late, against 35% citywide.
- At 14:00, 33% of calls here were late, and the simple neighbourhood-and-time rule would not alert either.
NOTE: This call is close to the cut-off and riskier than 79% of 2025 calls. PITT predicts risk and does not show that backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: False. What happened: patient waited 6.0 minutes.

## Call 260393487: No alert, slow area, patient was late

**Call record**

```json
{
 "call_number": "260393487",
 "received": "2026-02-08 22:16:03-08:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 43.4% (alert cut-off 49.5%)
WHY:
- The score is below the cut-off, so PITT gives no backup alert.
- Outer Richmond is a slow area. 51% of its 2022-2024 calls were late, against 35% citywide.
- This call scores riskier than 73% of 2025 calls, and 41% of calls here at 22:00 were late.
NOTE: PITT predicts risk. It doesn't show that early backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: False. What happened: patient waited 10.9 minutes.

## Call 261000543: No alert, slow area, patient was late

**Call record**

```json
{
 "call_number": "261000543",
 "received": "2026-04-10 07:06:59-07:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 39.3% (alert cut-off 49.5%)
WHY:
- The risk is below the alert cut-off, so PITT does not trigger a backup alert.
- Sunset/Parkside is a slow area. 55% of its 2022-2024 calls were late, against 35% citywide.
- At 7am, 53% of past calls here were late. The call is also riskier than 67% of 2025 calls.
NOTE: PITT predicts risk. It doesn't show that early backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: False. What happened: patient waited 11.6 minutes.

## Call 260392973: No alert, slow area, patient was on time

**Call record**

```json
{
 "call_number": "260392973",
 "received": "2026-02-08 19:03:07-08:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: REVIEW
RISK: 44.8% (alert cut-off 49.5%)
WHY:
- The risk is below the alert cut-off, so the model gives no backup alert.
- Sunset/Parkside is a slow area. 55% of its 2022–2024 calls were late, against 35% citywide.
- At 19:00 in this area, 47% of past calls were late. This call is riskier than 75% of 2025 calls.
NOTE: PITT predicts risk only and doesn't show that early backup shortens the wait, so the dispatcher decides.
```

**Checks:** expected REVIEW, recommended REVIEW, all automatic checks pass: False. What happened: patient waited 6.2 minutes.

## Call 262341263: Low risk, patient was on time

**Call record**

```json
{
 "call_number": "262341263",
 "received": "2026-08-22 11:49:05-07:00",
 "initial_priority": "E",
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

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 9.6% (alert cut-off 49.5%)
WHY:
- PITT gives this call no alert, because 9.6% is far below the 49.5% cut-off.
- The Tenderloin is not a slow area. 23% of its 2022–2024 calls were late, against 35% across the city.
- At 11:00 in the Tenderloin, 25% of past calls were late, and the simple area-and-time rule would not alert either.

NOTE: PITT predicts risk and doesn't show that backup shortens the wait, so the dispatcher still decides. Busy conditions now (19 calls in the last hour, 16 ambulances busy) are a reason to watch this call.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: True. What happened: patient waited 6.8 minutes.

## Call 260843271: Low risk, patient was on time

**Call record**

```json
{
 "call_number": "260843271",
 "received": "2026-03-25 19:49:42-07:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 16.9% (alert cut-off 49.5%)
WHY:
- The model gave no alert. The risk is well below the cut-off, and this call is riskier than only 10% of 2025 calls.
- The Tenderloin is not a slow area. In 2022-2024, 23% of its calls were late, against 35% citywide.
- At 7pm (hour 19), 18% of past Tenderloin calls were late, and the simple neighbourhood-and-time rule also gives no alert.

NOTE: PITT predicts risk only. It doesn't show that backup shortens the wait, so the dispatcher makes the final decision, for example if 16 busy ambulances or the Giants home game worries you.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: False. What happened: patient waited 4.5 minutes.

## Call 260902934: Low risk, patient was late (missed)

**Call record**

```json
{
 "call_number": "260902934",
 "received": "2026-03-31 19:38:08-07:00",
 "initial_priority": "3",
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

**Assistant answer**

```
RECOMMENDATION: STANDARD
RISK: 14.2% (alert cut-off 49.5%)
WHY:
- The score is well below the cut-off, so PITT raises no alert. This call is riskier than only 3% of 2025 calls.
- The Mission is not a slow area. In 2022–2024, 23% of its calls were late, against 35% citywide.
- At 7 pm, 21% of Mission calls were late, which is also low.
NOTE: PITT predicts risk but does not show that backup shortens the wait, so the dispatcher makes the final call, for example given the 16 busy ambulances and the rain.
```

**Checks:** expected STANDARD, recommended STANDARD, all automatic checks pass: False. What happened: patient waited 51.2 minutes.
