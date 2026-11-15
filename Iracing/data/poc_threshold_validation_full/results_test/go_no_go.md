# Go/No-Go -- POC de validacao de construto e calibracao de limiares

**Resultado: INCONCLUSIVO (amostra exploratoria, n < 100)**

- Avaliadores: 3 (R91, R92, R93); paineis rotulados: 12
- Regras com kappa > 0.4: 0 / 10 (criterio: >= 8)
- Limiares avaliaveis com theta* em f in [0.5, 1.5]: 2 / 10 (criterio: maioria, i.e. > 5.0)

## Suporte -- concordancia por regra

```
                  Rule_ID  n         kappa   kappa_ci_lo  kappa_ci_hi
          ENTRY_OVER_SLOW 12  3.076923e-01 -3.330669e-16 1.000000e+00
  LATE_THROTTLE_LOW_SPEED 12  2.500000e-01 -2.500000e-01 8.750000e-01
            LATE_ROTATION 12  2.664535e-16 -3.330669e-16 2.664535e-16
   BRAKING_POINT_MISMATCH 12  0.000000e+00  0.000000e+00 0.000000e+00
        OVER_BRAKING_PEAK 12  0.000000e+00 -3.330669e-16 2.664535e-16
  THROTTLE_STEER_CONFLICT 12  0.000000e+00 -3.330669e-16 2.664535e-16
       POOR_TRAIL_BRAKING 12 -9.090909e-02 -2.075000e-01 0.000000e+00
AGGRESSIVE_UNSTABLE_BRAKE 12 -9.090909e-02 -2.000000e-01 0.000000e+00
         STEER_EFFICIENCY 12 -9.090909e-02 -2.500000e-01 0.000000e+00
        EXIT_SPEED_LEGACY 12 -1.428571e-01 -3.333333e-01 2.664535e-16
```

## Suporte -- theta* por limiar avaliavel

```
            Param                   Rule_ID  f_star  f_star_ok
       RAMP_RATIO AGGRESSIVE_UNSTABLE_BRAKE    0.25      False
       CONS_RATIO AGGRESSIVE_UNSTABLE_BRAKE    0.25      False
   ENTRY_SLOW_REL           ENTRY_OVER_SLOW    0.25      False
 ENTRY_BRAKE_GATE           ENTRY_OVER_SLOW    0.25      False
      TRAIL_RATIO        POOR_TRAIL_BRAKING    1.50       True
  STEER_RMS_RATIO          STEER_EFFICIENCY    0.25      False
     SMOOTH_RATIO   LATE_THROTTLE_LOW_SPEED    0.75       True
          EXIT_DV   LATE_THROTTLE_LOW_SPEED    2.00      False
        LEGACY_DV         EXIT_SPEED_LEGACY    3.00      False
LEGACY_BRAKE_GATE         EXIT_SPEED_LEGACY    0.25      False
```