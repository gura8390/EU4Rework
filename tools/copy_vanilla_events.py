"""Copy the vanilla event files targeted by the vanilla rework into source/events.

Copies byte-for-byte so the original encoding (cp1252 or UTF-8 without BOM) is preserved.
AdvisorEvents.txt does not exist in this EU4 build; GreatMen.txt is the advisor-event file
(ADVISOR_eventPicture) and is copied in its place.

Existing destination files are skipped by default so that already-capped overrides are not
overwritten with pristine vanilla; pass --force to re-copy every listed file from the game.

Stage 9 (full vanilla rework) adds all remaining 155 vanilla event files that still contain
`add_years_of_income`, bringing the total override set to 174 vanilla files (826 active
occurrences). Stage 10 adds three further vanilla files touched by the P1 rework (generic
regency events, generic trade events, and the estate privilege/agenda dispatcher) so those
edits can live in source/events as well.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from eu4_paths import eu4_game_dir

GAME_EVENTS = eu4_game_dir() / "events"
DEST = Path(__file__).resolve().parent.parent / "source" / "events"

FILES = [
    # Stage 5: first ten vanilla override files (already capped)
    "RandomEvents.txt",
    "PersonalityEvents.txt",
    "ChineseFactions.txt",
    "TributaryEvents.txt",
    "ideagroups.txt",
    "Republics.txt",
    "Dynastic.txt",
    "GenericOnActionEvents.txt",
    "PurelyNasty.txt",
    "GreatMen.txt",
    # Stage 8 (part 1): remaining nine high-frequency add_years_of_income files
    "FlavorTUR.txt",
    "MuslimDLC.txt",
    "Buddhism.txt",
    "DiscoveryofTheFarEast.txt",
    "flavorJAP.txt",
    "FlavorRUS.txt",
    "flavorBRAPRU.txt",
    "flavorINC.txt",
    "FlavorSWE.txt",
    # Stage 9: full vanilla rework - remaining 155 files with uncapped add_years_of_income
    "Anglican_events.txt", "AoWEvents.txt", "ArmyProfessionalism.txt", "CanalEvents.txt",
    "Catholic.txt", "CentralAfrican.txt", "Colonial.txt", "ColonialNation.txt",
    "Confucianism.txt", "ConsortEvents.txt", "Coptic.txt", "CorruptionEvents.txt",
    "coup_in_palace.txt", "CulturalEvents.txt", "CultureandReligionEvents.txt", "Decadence.txt",
    "Devotion.txt", "disaster_CivilWar.txt", "disaster_court_and_country.txt", "disaster_eng_civil_war.txt",
    "disaster_ENG_WarOfTheRoses.txt", "disaster_InternalConflicts.txt", "disaster_Liberalism.txt", "disaster_ming_crisis.txt",
    "disaster_ottoman_power_struggle.txt", "disaster_PeasantsWar.txt", "disaster_ReligiousTurmoil.txt", "disaster_time_of_troubles.txt",
    "disaster_TUR_JanissaryDecadence.txt", "ElectiveMonarchy.txt", "Empires.txt", "estate_burghers.txt",
    "estate_church.txt", "estate_cossacks.txt", "estate_dhimmi.txt", "estate_jains.txt",
    "estate_janissaries.txt", "estate_marathas.txt", "estate_nobles.txt", "estate_tribes.txt",
    "estate_vaisyas.txt", "ExplorationEvents.txt", "Extended_Regencies.txt", "Fetishist.txt",
    "FlagshipEvents.txt", "flavorAIMARA.txt", "flavorAJU.txt", "flavorARA.txt",
    "flavorARB.txt", "flavorAYU.txt", "flavorAZT.txt", "flavorBAH.txt",
    "flavorBAV.txt", "FlavorBUR.txt", "flavorBYZ.txt", "flavorCRI.txt",
    "flavorDaimyo.txt", "flavorDAN.txt", "FlavorENG.txt", "flavorETH.txt",
    "flavorFEO.txt", "FlavorFRA.txt", "FlavorGBR.txt", "flavorGUA.txt",
    "flavorGUJ.txt", "FlavorHAB.txt", "flavorHOL.txt", "flavorHSA.txt",
    "flavorHSN.txt", "flavorHUN.txt", "flavorITA.txt", "flavorJNP.txt",
    "flavorKBO.txt", "flavorKNI.txt", "flavorKOR.txt", "flavorLIT.txt",
    "flavorLIV.txt", "flavorMAI.txt", "flavorMAL.txt", "flavorMAM.txt",
    "flavorMAY.txt", "flavorMER.txt", "flavorMLC.txt", "flavorMNG.txt",
    "flavorMOL.txt", "flavorNOR.txt", "flavorORI.txt", "flavorORL.txt",
    "flavorPAP.txt", "FlavorPER.txt", "flavorPOL.txt", "FlavorPOR.txt",
    "flavorRIG.txt", "flavorSCO.txt", "flavorSIO.txt", "FlavorSPA.txt",
    "flavorSWA.txt", "flavorTEU.txt", "flavorTIM.txt", "FlavorVEN.txt",
    "flavorVIJ.txt", "flavorZAN.txt", "FreeCities.txt", "GC_Mission_Events.txt",
    "Governments.txt", "Hinduism.txt", "Industrialization.txt", "Innovativeness.txt",
    "institutions.txt", "Inti.txt", "InvestmentEvents.txt", "Jewish.txt",
    "MamlukEvents.txt", "MayaReligion.txt", "Mercantilism.txt", "MercenaryEvents.txt",
    "Missionaries.txt", "MonsoonEvents.txt", "Monument_Events.txt", "MuslimPietyEvents.txt",
    "MuslimSchoolEvents.txt", "Nahuatl.txt", "NationalBank.txt", "NativeAmerican.txt",
    "Orthodox.txt", "OrthodoxIcons.txt", "PapalTitheEvents.txt", "Parlaments.txt",
    "Patriarchs.txt", "PersianInfluence.txt", "PirateEvents.txt", "PriceChanges.txt",
    "PropagateReligionEvents.txt", "Protestantism.txt", "Reforms.txt", "RepublicFactions.txt",
    "RussianPrincipalities.txt", "RussianTsardom.txt", "SailorEvents.txt", "SevenCities.txt",
    "Shinto.txt", "SiberianColonization.txt", "Streltsy.txt", "SubjectInteractionEvents.txt",
    "Tengri.txt", "Theocracies.txt", "ThePapacy.txt", "Totemism.txt",
    "TradeCompanyEvents.txt", "TradeLeague.txt", "TradePolicyEvents.txt", "TribalFederationEvents.txt",
    "TYWEvents.txt", "USADLC.txt", "WestAfrican.txt",
    # Stage 10: extra vanilla files edited by the P1 rework (no income effects of their own)
    "EstatePrivilegesAndAgendasEvents.txt",
    "estate_led_regencies.txt",
    "Trade.txt",
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force",
        action="store_true",
        help="overwrite existing destination files (discards income caps already applied to them)",
    )
    args = parser.parse_args()

    DEST.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        src = GAME_EVENTS / name
        if not src.is_file():
            raise SystemExit(f"missing vanilla file: {src}")
        dst = DEST / name
        if dst.exists() and not args.force:
            print(f"skipped {name} (already in source/events; use --force to overwrite)")
            continue
        shutil.copy2(src, dst)
        print(f"copied {name} ({dst.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
