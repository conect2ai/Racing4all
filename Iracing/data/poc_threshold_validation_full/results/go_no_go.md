# Go/No-Go -- POC de validacao de construto e calibracao de limiares

**Resultado: NO-GO**

- Avaliadores: 1 (R00); paineis rotulados: 150
- Regras com kappa > 0.4: 2 / 10 (criterio: >= 8)
- Limiares avaliaveis com theta* em f in [0.5, 1.5]: 4 / 12 (criterio: maioria, i.e. > 6.0)

## Suporte -- concordancia por regra

```
                  Rule_ID   n     kappa   kappa_ci_lo  kappa_ci_hi
        OVER_BRAKING_PEAK 150  0.559040  3.044733e-01 7.747748e-01
   BRAKING_POINT_MISMATCH 150  0.467290  2.514690e-01 6.560026e-01
AGGRESSIVE_UNSTABLE_BRAKE 150  0.334423  9.906627e-02 5.553038e-01
        EXIT_SPEED_LEGACY 150  0.323512  2.000000e-01 4.423199e-01
          ENTRY_OVER_SLOW 150  0.315975  1.151064e-01 5.027385e-01
  LATE_THROTTLE_LOW_SPEED 150  0.260071  9.069782e-02 4.335916e-01
         STEER_EFFICIENCY 150  0.158991 -7.612556e-03 3.329172e-01
       POOR_TRAIL_BRAKING 150  0.000000  0.000000e+00 7.569702e-16
  THROTTLE_STEER_CONFLICT 150  0.000000 -6.167906e-16 7.569702e-16
            LATE_ROTATION 150 -0.013296 -4.023381e-02 2.730057e-16
```

## Suporte -- theta* por limiar avaliavel

```
            Param                   Rule_ID  f_star  f_star_ok
   BRAKE_DIST_TOL    BRAKING_POINT_MISMATCH    0.50       True
  OVERBRAKE_DELTA         OVER_BRAKING_PEAK    0.40      False
       RAMP_RATIO AGGRESSIVE_UNSTABLE_BRAKE    0.60       True
       CONS_RATIO AGGRESSIVE_UNSTABLE_BRAKE    1.00       True
   ENTRY_SLOW_REL           ENTRY_OVER_SLOW    0.25      False
 ENTRY_BRAKE_GATE           ENTRY_OVER_SLOW    0.75       True
           MRP_DT             LATE_ROTATION    3.00      False
  STEER_RMS_RATIO          STEER_EFFICIENCY    0.40      False
     SMOOTH_RATIO   LATE_THROTTLE_LOW_SPEED    0.25      False
          EXIT_DV   LATE_THROTTLE_LOW_SPEED    0.25      False
        LEGACY_DV         EXIT_SPEED_LEGACY    0.40      False
LEGACY_BRAKE_GATE         EXIT_SPEED_LEGACY    0.40      False
```