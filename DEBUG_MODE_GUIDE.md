# Debug Mode - Troubleshooting Sensor Contact Issue

## Problem
Sensor pokazuje "⚠️ Sensor not in contact" mimo że jest założony.

## Solution: Use Debug Mode

Uruchom aplikację w trybie debug, aby zobaczyć surowe dane z czujnika:

```bash
poetry run python -m garmin_hrm_dual_monitor --debug
```

## Co pokazuje Debug Mode:

```
[DEBUG] Raw data: 14 4d
[DEBUG] Flag byte: 0x14 (0b00010100)
[DEBUG] HR Format: UINT8
[DEBUG] Contact status bits: 0b10 (value=2)
[DEBUG] Contact detected: False
Heart Rate: 77 bpm (⚠️  Sensor not in contact)
```

### Interpretacja flag byte:

**Bit Layout:**
```
Bit 7 6 5 4 3 2 1 0
    | | | | | +-+-+--- Bits 0: HR Format (0=UINT8, 1=UINT16)
    | | | | +--------- Bit 3: Energy Expended
    | | | +----------- Bit 4: RR-Interval
    | +-+------------- Bits 1-2: Sensor Contact Status
    +----------------- Bits 5-7: Reserved
```

**Sensor Contact Status (Bits 1-2):**
- `0b00` (0) = Not supported
- `0b01` (1) = Supported, contact detected ✓
- `0b10` (2) = Supported, NO contact ⚠️
- `0b11` (3) = Supported, contact detected ✓

### Przykłady:

#### Przykład 1: Sensor in Contact
```
Flag: 0x06 = 0b00000110
Bits 1-2: 0b11 (3) → Contact detected ✓
```

#### Przykład 2: Sensor NOT in Contact
```
Flag: 0x14 = 0b00010100
Bits 1-2: 0b10 (2) → NO contact ⚠️
```

#### Przykład 3: Not Supported (some devices)
```
Flag: 0x00 = 0b00000000
Bits 1-2: 0b00 (0) → Feature not supported
```

## Co sprawdzić:

1. **Uruchom w trybie debug i sprawdź wartość "contact_status_value":**
   - Jeśli pokazuje `0` → czujnik nie wspiera tej funkcji (to OK)
   - Jeśli pokazuje `2` → czujnik NIE wykrywa kontaktu
   - Jeśli pokazuje `1` lub `3` → czujnik wykrywa kontakt ✓

2. **Jeśli pokazuje `2` mimo założenia:**
   - Sprawdź czy pas jest dobrze zaciśnięty
   - Zwilż elektrody na czujniku
   - Sprawdź czy czujnik jest dobrze ustawiony (elektrody do skóry)
   - Niektóre czujniki potrzebują chwili na stabilizację

3. **Jeśli pokazuje `0` (not supported):**
   - Twój czujnik może nie wspierać sensor contact detection
   - To normalne dla niektórych starszych modeli
   - Możesz zaufać wartości HR nawet bez tego

## Zaktualizowany kod:

Kod został zaktualizowany aby akceptować zarówno wartość `1` jak i `3` jako "contact detected":

```python
contact_detected = sensor_contact_status in [0x01, 0x03]
```

## Testowanie:

Uruchom z debugiem i:
1. Załóż czujnik → sprawdź wartość flag
2. Zdejmij czujnik → sprawdź jak się zmienia
3. Wyłącz czujnik → sprawdź czy wykrywa rozłączenie

Prześlij mi output z trybu debug, to pomogę zdiagnozować problem! 🔍
