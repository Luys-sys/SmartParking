-- Clean development schema derived from the original SQL export. Run once on SQL Server 2022
-- or later against an empty environment. No seed records or Windows paths.
USE master;
GO
IF DB_ID(N'smartparking_management') IS NULL
    CREATE DATABASE smartparking_management;
GO
USE smartparking_management;
GO
SET XACT_ABORT ON;
BEGIN TRANSACTION;

CREATE TABLE dbo.Users (
    user_id int IDENTITY PRIMARY KEY,
    full_name varchar(100) NOT NULL,
    email varchar(100) NOT NULL UNIQUE,
    phone varchar(20) NULL,
    password_hash varchar(255) NOT NULL,
    role varchar(20) NOT NULL CHECK (role IN ('admin','driver','provider')),
    created_at datetime NOT NULL DEFAULT GETDATE()
);

CREATE TABLE dbo.ParkingLot (
    lot_id int IDENTITY PRIMARY KEY,
    lot_name varchar(100) NOT NULL,
    address varchar(150) NOT NULL,
    total_spaces int NOT NULL CHECK (total_spaces > 0),
    provider_id int NOT NULL REFERENCES dbo.Users(user_id)
);

CREATE TABLE dbo.ParkingSlot (
    slot_id int IDENTITY PRIMARY KEY,
    slot_number varchar(10) NOT NULL,
    floor_level int NOT NULL,
    slot_type varchar(20) NOT NULL CHECK (slot_type IN ('standard','disabled','electric','vip')),
    status varchar(20) NOT NULL CHECK (status IN ('available','reserved','occupied','out_of_service')),
    lot_id int NOT NULL REFERENCES dbo.ParkingLot(lot_id),
    UNIQUE (lot_id, slot_number)
);

CREATE TABLE dbo.Vehicle (
    vehicle_id int IDENTITY PRIMARY KEY,
    plate_number varchar(20) NOT NULL UNIQUE,
    model varchar(50) NOT NULL,
    color varchar(30) NOT NULL
);

CREATE TABLE dbo.VehicleAssignment (
    assignment_id int IDENTITY PRIMARY KEY,
    user_id int NOT NULL REFERENCES dbo.Users(user_id),
    vehicle_id int NOT NULL REFERENCES dbo.Vehicle(vehicle_id),
    assigned_at datetime NOT NULL DEFAULT GETDATE(),
    UNIQUE (user_id, vehicle_id)
);

CREATE TABLE dbo.Reservation (
    reservation_id int IDENTITY PRIMARY KEY,
    start_time datetime NOT NULL,
    end_time datetime NOT NULL,
    status varchar(20) NOT NULL CHECK (status IN ('pending','confirmed','cancelled','completed')),
    slot_id int NOT NULL REFERENCES dbo.ParkingSlot(slot_id),
    assignment_id int NOT NULL REFERENCES dbo.VehicleAssignment(assignment_id),
    CHECK (end_time > start_time)
);

CREATE TABLE dbo.Payment (
    payment_id int IDENTITY PRIMARY KEY,
    amount decimal(10,2) NOT NULL CHECK (amount >= 0),
    payment_date datetime NOT NULL,
    payment_method varchar(20) NOT NULL CHECK (payment_method IN ('cash','card','online')),
    payment_status varchar(20) NOT NULL CHECK (payment_status IN ('paid','pending','failed')),
    reservation_id int NOT NULL UNIQUE REFERENCES dbo.Reservation(reservation_id),
    created_at datetime NOT NULL DEFAULT GETDATE()
);

CREATE TABLE dbo.ParkingSession (
    session_id int IDENTITY PRIMARY KEY,
    entry_time datetime NOT NULL,
    exit_time datetime NULL,
    duration int NULL,
    total_fee decimal(10,2) NULL DEFAULT 0 CHECK (total_fee >= 0),
    slot_id int NOT NULL REFERENCES dbo.ParkingSlot(slot_id),
    assignment_id int NOT NULL REFERENCES dbo.VehicleAssignment(assignment_id),
    CHECK (exit_time IS NULL OR exit_time > entry_time)
);

CREATE INDEX idx_parkingslot_status ON dbo.ParkingSlot(status);
CREATE INDEX idx_reservation_start_time ON dbo.Reservation(start_time);
CREATE INDEX idx_payment_status ON dbo.Payment(payment_status);
COMMIT;
GO
