"""Activity defaults: what a Library action replaces and how much it saves per unit of size, with sources.

The online tool works out the yearly kWh only for solar and wind. For other actions the GHG cut needs a baseline
(what the project replaces) and per-unit activity figures. These defaults let suggest.py fill them in, so the user
only confirms. Each value carries its source; values marked Assumption should be checked locally.
Used by suggest.py. Add more with mylib.py (per-unit keys end in _per_unit and are multiplied by the size).
"""

# Diesel pump price by country (local currency per litre), with source. Others: the user is asked.
DIESEL = {'India': (95.20, 'INR', 'Diesel pump price in Delhi, Rs 95.20 per litre on 16 December 2026 (HDFC Sky fuel price report); use the local price')}

BUS_DAYS = 300  # Assumption: operating days a year for a city bus
BUS_KM_DAY = 148  # ICCT and MANIT (Oct 2026), Indore: median electric bus runs 148 km a day
BUS_KM = BUS_DAYS * BUS_KM_DAY
DIESEL_BUS_KMPL = 3.74  # C40 (July 2020), Benefits of Urban Climate Action, BMTC 2018-19: 3.74 km per litre
EBUS_KWH_KM = 0.85  # ICCT and MANIT (Oct 2026), Indore: electric buses use 0.85 kWh per km
H2_KG_KM = 0.09  # JIVE 2 fuel cell buses: 5.5 to 9.1 kg per 100 km, target under 9 (CORDIS, Nov 2025); The Week (May 2026): about 1 kg per 10 km
H2_PRICE_INR = 400  # The Week (May 2026): about Rs 40 per km at about 1 kg per 10 km, so about Rs 400 per kg
H2_BUS_INR = 25000000  # The Week (May 2026): each hydrogen bus costs Rs 2.5 crore
# kg CO2e per kg of hydrogen, by how it is made
H2_EF = {'green': (2.0, 'Green hydrogen: up to 2 kg CO2e per kg (India Green Hydrogen Standard, MNRE, Aug 2023), taken at the limit to be safe'),
         'grey': (11.0, 'Grey hydrogen from natural gas: 10 to 12 kg CO2e per kg (IEA Global Hydrogen Review 2024), midpoint')}

SRC_BUS = (f"{BUS_KM_DAY} km a day (ICCT and MANIT, Indore, Oct 2026) × {BUS_DAYS} days (Assumption) = {BUS_KM:,} km a bus a year; "
           f"the diesel bus it replaces does {DIESEL_BUS_KMPL} km per litre (C40 2020, BMTC 2018-19)")


def ebus(size):
    return {
        'fuel': ('diesel', 'the electric bus replaces a diesel bus'),
        'fuelL': (round(size * BUS_KM / DIESEL_BUS_KMPL), f"diesel saved: {SRC_BUS}"),
        'kwhu': (round(size * BUS_KM * EBUS_KWH_KM), f"electricity to charge: {EBUS_KWH_KM} kWh per km (ICCT and MANIT, Indore, Oct 2026) × {BUS_KM:,} km × buses"),
    }


def h2bus(size, h2='green'):
    ef, efsrc = H2_EF.get(h2, H2_EF['green'])
    kg = round(size * BUS_KM * H2_KG_KM)
    return {
        'fuel': ('diesel', 'the hydrogen bus replaces a diesel bus'),
        'fuelL': (round(size * BUS_KM / DIESEL_BUS_KMPL), f"diesel saved: {SRC_BUS}"),
        'h2kg': (kg, f"hydrogen used: {H2_KG_KM * 100:g} kg per 100 km (JIVE 2 fuel cell buses, CORDIS Nov 2025) × {BUS_KM:,} km × buses"),
        'goth': (round(-kg * ef / 1000, 2), f"emissions from making the hydrogen (shown as a negative cut): {kg:,} kg × {ef:g} kg CO2e per kg. {efsrc}"),
        'ooth_inr': (kg * H2_PRICE_INR, f"hydrogen bought: {kg:,} kg × about Rs {H2_PRICE_INR} per kg (The Week, May 2026: about Rs 40 per km). Use the supplier's price"),
        'uc_inr': (H2_BUS_INR, 'Hydrogen fuel cell bus about Rs 2.5 crore each (The Week, May 2026). The Library prices this action with the electric bus, which is cheaper'),
    }


def streetlight(size):
    return {'kwhtyped': (round(size * 672), "electricity saved: 672 kWh a light a year (India's Street Light National Programme: 8,806 million kWh a year saved by 13.1 million LED streetlights, PIB 1 Aug 2024) × lights")}


def led_lamp(size):
    return {'kwhtyped': (round(size * 130), 'electricity saved: 130 kWh a lamp a year (UJALA: 47,768 million kWh a year saved by 36.78 crore LED bulbs, PIB dashboard Sept 2021) × lamps')}


def pump(size):
    return {'kwhtyped': (round(size * 20 * 365 * 0.25), 'electricity saved: pump kW × 20 hours a day × 365 days × 25% saving (Assumption: confirm hours and saving with a pump energy audit)')}


def helper_for(action, item):
    """Return (name, function) for a Library action, or (None, None)."""
    a = action.lower()
    if 'hydrogen' in a and 'bus' in a and 'electric bus' not in a:
        return 'hydrogen bus', h2bus
    if item == 'Electric bus (12 m)':
        return 'electric bus', ebus
    if item == 'LED streetlight fitting, installed':
        return 'LED streetlights', streetlight
    if item == 'LED lamp (buildings)':
        return 'LED lamps', led_lamp
    if item == 'Energy-efficient pump':
        return 'efficient pumps', pump
    return None, None
