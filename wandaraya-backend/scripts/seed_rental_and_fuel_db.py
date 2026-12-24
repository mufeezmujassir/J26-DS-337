"""
Seeds PostgreSQL with Sri Lanka Vehicle Rental Rates, Bike Rentals, and Updated CEYPETCO Fuel Prices.
Source data: Malkey (self-drive & with-driver), VIP Travels, Rent Me Moto, CEYPETCO (21-22 Dec 2026).
"""

import os
import sys
from datetime import date, datetime, timezone
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.config import settings
from app.models.fuel import FuelPrice, VehicleFuelEfficiency, VehicleRentalRate

RETRIEVED_DATE = date(2026, 12, 22)
FUEL_DATE = date(2026, 12, 21)

UPDATED_FUEL_PRICES = [
    ("Petrol 92 Octane", 394.0),
    ("Petrol 95 Octane", 490.0),
    ("Auto Diesel", 397.0),
]

# (Vehicle, Category, Month LKR, Week LKR, Excess/km, Deposit, Fuel Type, Est km/L)
MALKEY_SELF_DRIVE = [
    ("Suzuki Alto Manual", "General Cars", 89500, 32500, 65, 25000, "Petrol 92 Octane", 18.0),
    ("Suzuki Alto K10 Auto", "General Cars", 89500, 35000, 65, 25000, "Petrol 92 Octane", 17.0),
    ("Perodua (Daihatsu) Axia Auto", "General Cars", 99500, 39500, 75, 25000, "Petrol 92 Octane", 16.0),
    ("Suzuki Celerio", "General Cars", 99500, 39500, 75, 25000, "Petrol 92 Octane", 17.0),
    ("Toyota Vitz", "Premium Cars", 140000, 45000, 75, 30000, "Petrol 92 Octane", 15.0),
    ("Perodua Bezza Sedan 2017", "Premium Cars", 145000, 45000, 75, 30000, "Petrol 92 Octane", 16.0),
    ("Suzuki Swift", "Premium Cars", 150000, 49500, 85, 30000, "Petrol 92 Octane", 14.0),
    ("Toyota Aqua Auto", "Premium Cars", 150000, 49500, 75, 30000, "Petrol 92 Octane", 22.0),
    ("Perodua Bezza Sedan Auto 2019", "Premium Cars", 165000, 49500, 85, 30000, "Petrol 92 Octane", 17.0),
    ("Hyundai Grand i10", "Premium Cars", 175000, 59500, 85, 30000, "Petrol 92 Octane", 14.0),
    ("Perodua Bezza Sedan 2025", "Premium Cars", 195000, 65000, 85, 30000, "Petrol 92 Octane", 17.0),
    ("Proton Saga 2023", "Premium Cars", 195000, 65000, 85, 30000, "Petrol 92 Octane", 12.0),
    ("Toyota Axio NKR 165", "Premium Cars", 225000, 65000, 85, 30000, "Petrol 92 Octane", 18.0),
    ("Toyota Axio NKR 165 (2025 Reg)", "Premium Cars", 325000, 95000, 125, 30000, "Petrol 92 Octane", 16.0),
    ("Toyota Premio", "Premium Cars", 325000, 95000, 125, 30000, "Petrol 92 Octane", 12.0),
    ("Mitsubishi L300 (6-9 Passenger) Dual A/C", "Buses, Vans and MPV", 195000, 55000, 65, 30000, "Auto Diesel", 9.0),
    ("Toyota Regius Petrol Grade II", "Buses, Vans and MPV", 245000, 70000, 95, 30000, "Petrol 92 Octane", 8.0),
    ("Toyota Regius New Petrol Grade I", "Buses, Vans and MPV", 285000, 85000, 95, 30000, "Petrol 92 Octane", 8.0),
    ("Toyota Hiace Commuter 15 Seater A/C", "Buses, Vans and MPV", 295000, 95000, 125, 30000, "Auto Diesel", 10.0),
    ("Toyota Hilux 4WD Double Cab Grade II", "4WD & SUV", 245000, 75000, 95, 50000, "Auto Diesel", 10.0),
    ("Perodua Ativa", "4WD & SUV", 275000, 80000, 125, 50000, "Petrol 92 Octane", 14.0),
    ("Honda Vezel", "4WD & SUV", 275000, 75000, 95, 50000, "Petrol 92 Octane", 20.0),
    ("Suzuki Vitara", "4WD & SUV", 275000, 80000, 125, 50000, "Petrol 92 Octane", 12.0),
    ("DFSK 580", "4WD & SUV", 325000, 95000, 145, 50000, "Petrol 92 Octane", 10.0),
    ("Nissan X-Trail Diesel", "4WD & SUV", 325000, 95000, 145, 50000, "Auto Diesel", 11.0),
    ("Toyota Hilux 4WD Double Cab", "4WD & SUV", 325000, 95000, 145, 50000, "Auto Diesel", 10.0),
    ("Toyota Rush 7 Seater", "4WD & SUV", 325000, 95000, 145, 50000, "Petrol 92 Octane", 11.0),
    ("Nissan X-Trail", "4WD & SUV", 345000, 105000, 145, 50000, "Petrol 92 Octane", 10.0),
    ("Toyota Land Cruiser Prado TRJ 120", "4WD & SUV", 395000, 105000, 165, 100000, "Petrol 92 Octane", 8.0),
    ("Mitsubishi Montero", "4WD & SUV", 495000, 135000, 195, 100000, "Auto Diesel", 8.0),
    ("Mitsubishi Montero Sport", "4WD & SUV", 550000, 145000, 225, 100000, "Auto Diesel", 10.0),
    ("Toyota Prado 150", "4WD & SUV", 550000, 145000, 225, 100000, "Auto Diesel", 8.0),
]

# (Vehicle, Category, Per day LKR, Km incl/day, Extra km LKR)
MALKEY_WITH_DRIVER = [
    ("Perodua Bezza Sedan 2025", "Premium Cars", 15000, 100, 150),
    ("Proton Saga 2023", "Premium Cars", 15000, 100, 150),
    ("Toyota Axio NKR 165", "Premium Cars", 17500, 100, 175),
    ("Toyota Axio NKR 165 (2025 Reg)", "Premium Cars", 19500, 100, 195),
    ("Toyota Premio", "Premium Cars", 19500, 100, 195),
    ("Toyota Camry", "Luxury Cars", 24500, 80, 245),
    ("Chrysler 300c", "Luxury Cars", 34500, 80, 345),
    ("Mercedes Benz C 350", "Luxury Cars", 34500, 80, 345),
    ("Jaguar XF 3.0 V6", "Luxury Cars", 34500, 80, 345),
    ("Mercedes Benz E 250", "Luxury Cars", 39500, 80, 395),
    ("Mercedes Benz S-Class AMG LWB", "Luxury Cars", 65000, 80, 650),
    ("Mitsubishi L300 (6-9 Passenger)", "Buses, Vans and MPV", 14500, 80, 145),
    ("Toyota Hiace Commuter 15 Seater", "Buses, Vans and MPV", 17500, 80, 175),
    ("Grand Cabin 12 Seater 2015", "Buses, Vans and MPV", 18500, 80, 185),
    ("Toyota Coaster 29 Seater", "Buses, Vans and MPV", 22500, 80, 225),
    ("Toyota Voxy", "Buses, Vans and MPV", 24500, 80, 245),
    ("Toyota Grandia", "Buses, Vans and MPV", 24500, 80, 245),
    ("Volkswagen Caravelle", "Buses, Vans and MPV", 29500, 80, 295),
    ("Toyota Alphard (Grade II)", "Buses, Vans and MPV", 34500, 80, 345),
    ("Mercedes Benz Vito 6 Seater", "Buses, Vans and MPV", 34500, 80, 345),
    ("Toyota Alphard", "Buses, Vans and MPV", 39000, 80, 395),
    ("Mercedes Benz Sprinter", "Buses, Vans and MPV", 39500, 80, 395),
    ("Toyota Alphard Executive Lounge", "Buses, Vans and MPV", 45000, 80, 450),
    ("Suzuki Vitara", "4WD & SUV", 19000, 80, 195),
    ("DFSK 580", "4WD & SUV", 24500, 80, 245),
    ("Toyota Rush 7 Seater", "4WD & SUV", 24500, 80, 245),
    ("Toyota Hilux 4WD Double Cab", "4WD & SUV", 25000, 80, 250),
    ("BYD Sealion 5", "4WD & SUV", 26000, 80, 265),
    ("Nissan X-Trail", "4WD & SUV", 26000, 80, 265),
    ("Toyota Land Cruiser Prado TRJ 120", "4WD & SUV", 29500, 80, 295),
    ("Mitsubishi Montero Sport", "4WD & SUV", 29500, 80, 295),
    ("Mitsubishi Montero", "4WD & SUV", 29500, 80, 295),
    ("Toyota Prado 150", "4WD & SUV", 34500, 80, 345),
    ("BYD Sealion 8", "4WD & SUV", 35500, 80, 345),
    ("Toyota Land Cruiser Sahara 200 V8", "4WD & SUV", 39500, 80, 395),
]

# (Vehicle, Category, 3-7d, 8-14d, 15-21d, 22-30+d, Deposit)
VIP_PACKAGES = [
    ("Suzuki Wagon R Stingray", "Car", 6250, 6000, 5750, 5500, 75000),
    ("Toyota Aqua / Vitz", "Car", 7500, 7000, 6750, 6500, 75000),
    ("Toyota Axio WXB", "Car", 9000, 8500, 8000, 7500, 100000),
    ("Toyota Premio 260", "Car", 10000, 9250, 8750, 8250, 100000),
    ("Honda Vezel / C-HR", "SUV", 11500, 10750, 10250, 9500, 100000),
    ("Toyota HiAce KDH", "Van", 18500, 17500, 16750, 16000, 150000),
    ("Land Cruiser Prado 150", "SUV", 28000, 26500, 25250, 24000, 200000),
]

# (Bike, Category, Per day, Est km/L, Fuel Type)
BIKE_RENTALS = [
    ("Hero Dash", "Scooter", 2500, 45.0, "Petrol 92 Octane"),
    ("Hero Pleasure", "Scooter", 2500, 45.0, "Petrol 92 Octane"),
    ("Honda Dio", "Scooter", 3500, 45.0, "Petrol 92 Octane"),
    ("Honda Grazia", "Scooter", 3500, 45.0, "Petrol 92 Octane"),
    ("Yamaha Ray ZR", "Scooter", 3500, 50.0, "Petrol 92 Octane"),
    ("TVS NTorq", "Scooter", 3500, 40.0, "Petrol 92 Octane"),
    ("Suzuki Burgman", "Scooter", 4000, 45.0, "Petrol 92 Octane"),
    ("Senaro GM125", "Motorbike", 3000, 45.0, "Petrol 92 Octane"),
    ("Breezy", "Electric", 3000, None, "Electric"),
    ("Alpha Kai", "Electric", 3000, None, "Electric"),
]


def main() -> None:
    eng = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 5})
    VehicleRentalRate.__table__.create(bind=eng, checkfirst=True)
    FuelPrice.__table__.create(bind=eng, checkfirst=True)
    VehicleFuelEfficiency.__table__.create(bind=eng, checkfirst=True)

    with Session(eng) as db:
        # 1. Update CEYPETCO Fuel Prices (21 Dec 2026)
        for ftype, price in UPDATED_FUEL_PRICES:
            db.execute(
                text("UPDATE fuel_prices SET is_active = false WHERE fuel_type = :ft"),
                {"ft": ftype},
            )
            db.add(
                FuelPrice(
                    fuel_type=ftype,
                    price_per_litre_lkr=price,
                    effective_date=FUEL_DATE,
                    source_url="https://kiwi-money.com/rates/fuel-prices",
                    source_notice="CEYPETCO Retail Tariff (21 Dec 2026)",
                    last_verified_at=datetime.now(timezone.utc),
                    is_active=True,
                )
            )

        # 2. Replace active vehicle_rental_rates idempotently
        db.execute(text("DELETE FROM vehicle_rental_rates"))

        for name, cat, m_lkr, w_lkr, ex_km, dep, ftype, kml in MALKEY_SELF_DRIVE:
            db.add(
                VehicleRentalRate(
                    provider="Malkey Rent A Car",
                    rental_type="SELF_DRIVE",
                    vehicle_name=name,
                    category=cat,
                    daily_rate_lkr=round(w_lkr / 7.0, 2),
                    weekly_rate_lkr=float(w_lkr),
                    monthly_rate_lkr=float(m_lkr),
                    km_included_per_day=80.0,  # 560 km/week -> 80 km/day
                    excess_km_lkr=float(ex_km),
                    deposit_lkr=float(dep),
                    includes_driver=False,
                    vat_pct=21.3,
                    fuel_type=ftype,
                    est_km_per_litre=kml,
                    source_url="https://www.malkey.lk/rates/self-drive-rates/",
                    source_retrieved_date=RETRIEVED_DATE,
                    notes="Weekly allowance 560 km; Monthly 2,400 km. 21.3% SSCL+VAT & tolls/parking extra.",
                )
            )

        for name, cat, d_lkr, km_incl, ex_km in MALKEY_WITH_DRIVER:
            db.add(
                VehicleRentalRate(
                    provider="Malkey Rent A Car",
                    rental_type="WITH_DRIVER",
                    vehicle_name=name,
                    category=cat,
                    daily_rate_lkr=float(d_lkr),
                    km_included_per_day=float(km_incl),
                    excess_km_lkr=float(ex_km),
                    includes_driver=True,
                    vat_pct=18.0,
                    source_url="https://www.malkey.lk/rates/with-driver-rates/",
                    source_retrieved_date=RETRIEVED_DATE,
                    notes="Driver overtime (>8h: 150 LKR/h), night-out (300 LKR/day + meals/accomm) extra; 18% VAT applies.",
                )
            )

        for name, cat, d3_7, d8_14, d15_21, d22_30, dep in VIP_PACKAGES:
            db.add(
                VehicleRentalRate(
                    provider="VIP Travels",
                    rental_type="VIP_PACKAGE",
                    vehicle_name=name,
                    category=cat,
                    daily_rate_lkr=float(d3_7),
                    tier_3_7_days_lkr=float(d3_7),
                    tier_8_14_days_lkr=float(d8_14),
                    tier_15_21_days_lkr=float(d15_21),
                    tier_22_30_days_lkr=float(d22_30),
                    km_included_per_day=100.0,
                    deposit_lkr=float(dep),
                    includes_driver=False,
                    vat_pct=0.0,
                    source_url="https://viptravels.lk/car-rental-sri-lanka",
                    source_retrieved_date=RETRIEVED_DATE,
                    notes="Self-drive, min 3 days, 100 km/day, insurance & airport pick-up included.",
                )
            )

        for name, cat, d_lkr, kml, ftype in BIKE_RENTALS:
            db.add(
                VehicleRentalRate(
                    provider="Rent Me Moto",
                    rental_type="BIKE_RENTAL",
                    vehicle_name=name,
                    category=cat,
                    daily_rate_lkr=float(d_lkr),
                    includes_driver=False,
                    vat_pct=0.0,
                    fuel_type=ftype,
                    est_km_per_litre=kml,
                    source_url="https://rentbikessrilanka.com",
                    source_retrieved_date=RETRIEVED_DATE,
                    notes="Scooter/Bike daily rental benchmark; km/L figures are estimates.",
                )
            )

        db.commit()

        rental_cnt = db.execute(text("SELECT COUNT(*) FROM vehicle_rental_rates")).scalar()
        fuel_rows = db.execute(
            text("SELECT fuel_type, price_per_litre_lkr FROM fuel_prices WHERE is_active = true ORDER BY fuel_type")
        ).fetchall()
        print(f"Seeded vehicle_rental_rates rows: {rental_cnt}")
        print(f"Active fuel_prices: {[(r[0], r[1]) for r in fuel_rows]}")


if __name__ == "__main__":
    main()
