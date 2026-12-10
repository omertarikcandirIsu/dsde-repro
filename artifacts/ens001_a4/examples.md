# A4 örnek: kaynak CV = 0 ama fiziksel ihlalli adaylar

## Ca1-2,3,30 seed 1, DSDE + EGECS, rules_off, derinlik 1
- Evaluator: CV = 0, cons = (0.0, 0.0, 0.0, 0.0, 0.0) → evaluator-fizibil
- Model: [('TIME_WINDOW', 2.287, 'drone 10: C15 arrives 48.287 > l 46')] → model-uygunsuz; both-fizibil değil, f_both / kısıtlı front (both) / temsilci dışında
- FC = 46.1, OC = 3.41323 (seed: FC = 42.74, OC = 2.514, CV = 0)
- Doğrulayıcının bilinen kaynak/model farkı notu: ['lateness model 2.28663 min vs source c4 0 (diff +2.28663); source: one loading queue per satellite, routes served in order of earliest window (time_violate.m); model: Eq. 25, theta x #delivery per drone (row 3); source reads T1(sat_prev, .) from a depot row (row 5)', 'battery overrun model 0 Wh vs source c2 0; OC model 3.407954061 vs source 3.413234717; source energy ignores theta (msecond leaves at max(ready, e1-fly1)); model delays departure by theta x #delivery, which changes hover times; truck arrival times differ (row 5)']

## Ca1-2,3,30 seed 1, DSDE + EGECS, rules_off, derinlik 1
- Evaluator: CV = 0, cons = (0.0, 0.0, 0.0, 0.0, 0.0) → evaluator-fizibil
- Model: [('TIME_WINDOW', 2.287, 'drone 10: C15 arrives 48.287 > l 46')] → model-uygunsuz; both-fizibil değil, f_both / kısıtlı front (both) / temsilci dışında
- FC = 46.1, OC = 3.41323 (seed: FC = 42.74, OC = 2.514, CV = 0)
- Doğrulayıcının bilinen kaynak/model farkı notu: ['lateness model 2.28663 min vs source c4 0 (diff +2.28663); source: one loading queue per satellite, routes served in order of earliest window (time_violate.m); model: Eq. 25, theta x #delivery per drone (row 3); source reads T1(sat_prev, .) from a depot row (row 5)', 'battery overrun model 0 Wh vs source c2 0; OC model 3.407954061 vs source 3.413234717; source energy ignores theta (msecond leaves at max(ready, e1-fly1)); model delays departure by theta x #delivery, which changes hover times; truck arrival times differ (row 5)']

## Ca1-2,3,30 seed 2, DSDE + EGECS, rules_off, derinlik 1
- Evaluator: CV = 0, cons = (0.0, 0.0, 0.0, 0.0, 0.0) → evaluator-fizibil
- Model: [('TIME_WINDOW', 2.287, 'drone 8: C15 arrives 48.287 > l 46')] → model-uygunsuz; both-fizibil değil, f_both / kısıtlı front (both) / temsilci dışında
- FC = 39.38, OC = 3.69387 (seed: FC = 36.02, OC = 2.7276, CV = 0)
- Doğrulayıcının bilinen kaynak/model farkı notu: ['lateness model 2.28663 min vs source c4 0 (diff +2.28663); source: one loading queue per satellite, routes served in order of earliest window (time_violate.m); model: Eq. 25, theta x #delivery per drone (row 3); source reads T1(sat_prev, .) from a depot row (row 5)', 'battery overrun model 0 Wh vs source c2 0; OC model 3.688588338 vs source 3.693868994; source energy ignores theta (msecond leaves at max(ready, e1-fly1)); model delays departure by theta x #delivery, which changes hover times; truck arrival times differ (row 5)']

## Ca1-2,3,30 seed 2, DSDE + EGECS, rules_off, derinlik 1
- Evaluator: CV = 0, cons = (0.0, 0.0, 0.0, 0.0, 0.0) → evaluator-fizibil
- Model: [('TIME_WINDOW', 2.287, 'drone 9: C15 arrives 48.287 > l 46')] → model-uygunsuz; both-fizibil değil, f_both / kısıtlı front (both) / temsilci dışında
- FC = 42.74, OC = 3.39353 (seed: FC = 39.38, OC = 2.49429, CV = 0)
- Doğrulayıcının bilinen kaynak/model farkı notu: ['lateness model 2.28663 min vs source c4 0 (diff +2.28663); source: one loading queue per satellite, routes served in order of earliest window (time_violate.m); model: Eq. 25, theta x #delivery per drone (row 3); source reads T1(sat_prev, .) from a depot row (row 5)', 'battery overrun model 0 Wh vs source c2 0; OC model 3.388245171 vs source 3.393525828; source energy ignores theta (msecond leaves at max(ready, e1-fly1)); model delays departure by theta x #delivery, which changes hover times; truck arrival times differ (row 5)']

