# PITT model card

Source: PITT Project 1 README and deck, slides 5 and 6.

## What PITT is
PITT (Patients In Time Tool) is a gradient boosting model that scores each priority 3 emergency medical call at the moment it arrives. The score is the estimated chance that the first ambulance arrives more than 10 minutes after the 911 call.

## What PITT reads
PITT reads 21 facts known when the call arrives: initial priority, location, time of day, day and month, calls in the previous hour, ambulances already busy, holiday, distance to the nearest fire station, previous-hour weather and Giants home games. It was trained on 157,242 calls from 2022 to 2024.

## How well PITT works
On unseen 2026 calls, PITT flagged 38.6% of late patients, against 32.4% for a simple neighbourhood-and-time rule. 64.5% of PITT alerts were truly late, against 55.8% for the rule. Ranking quality (AUC) was 0.719 against 0.656. The strongest clues are location, initial priority, hour and the number of ambulances busy.

## Limits of PITT
PITT predicts risk, not cause. It does not show that sending backup shortens the wait. About one in three PITT alerts is a false alarm, and PITT misses most late patients at the starting alert budget. It was tested on one year only. Locations are blurred coordinates published by the city.
