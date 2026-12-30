#!/usr/bin/env bash
# Every check that needs no browser, side by side. Usage: CORTEXA_TEST_DATA=<folder with datasets/> tools/check.sh
set -uo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.pixi/envs/dev/bin:$PATH" PYTHONPATH="$PWD/backend"
tools/build_swift.sh || exit 1
out="$(mktemp -d)"; names=(); pids=()
run() { local n="$1"; shift; names+=("$n"); ( "$@" >"$out/$n" 2>&1 ) & pids+=($!); }
py() { python -m pytest -q --no-header -p no:cacheprovider "$@"; }
engine() { (cd packages/engine && npx tsc --noEmit -p . && npx vitest run); }
web() { (cd apps/web && npx tsc --noEmit -p .); }
run rules       python tools/check_governance.py
run register    python tools/check_register.py
run layers      lint-imports
run engine      engine
run interface   web
run registry    py tests/backend/test_registry.py tests/backend/test_storage.py tests/backend/test_twins.py tests/backend/test_remote.py
run jobs        py tests/backend/test_jobs.py
run flight      py tests/backend/test_flight.py
run swift       py tests/backend/test_swift.py
run return      py tests/backend/test_recover.py
run wind        py tests/backend/test_wind.py
run balance     py tests/backend/test_balance.py
run yard        py tests/backend/test_yard.py
run fit         py tests/backend/test_fit.py
run year        py tests/backend/test_fleet_year.py
run service     py tests/backend/test_service.py
run faults      py tests/backend/test_faults.py
run campaign    py tests/backend/test_campaign.py
run safety      py tests/backend/test_safety.py
run orbit       py tests/backend/test_orbit.py
run sound       py tests/backend/test_sound.py
run walls       py tests/backend/test_walls.py
run repairs     py tests/backend/test_repairs.py
run unknown     py tests/backend/test_unknown.py
run laboratory  py tests/backend/test_laboratory.py
run mind        py tests/backend/test_mind.py
run expedition  py tests/backend/test_expedition.py
run ontheway    py tests/backend/test_on_the_way.py
run drives      py tests/backend/test_drives.py
run flights     py tests/backend/test_flights.py
run export      py tests/backend/test_export.py
run reference   py tests/backend/test_flight_reference.py
run voyages     py tests/backend/test_voyage.py -k "not (two_flights or down_up or round_the)"
run missions    py tests/backend/test_voyage.py -k "two_flights or down_up or round_the"
run docking     py tests/backend/test_docking.py
run halo        py tests/backend/test_halo.py
run programmes  py tests/backend/test_programmes.py
run stress      py tests/backend/test_stress.py tests/backend/test_frozen.py tests/backend/test_skins.py
run truth       py tests/backend/test_environment_truth.py
run works       py tests/backend/test_works.py tests/backend/test_pictures.py
run rockets     py tests/backend/test_rocketry.py
run sky         py tests/backend/test_sky.py
run acceptance  py tests/backend/test_acceptance.py
run designs     py tests/backend/test_designs.py
run api         py tests/backend/test_api.py
run drive       py tests/backend/test_drive.py
run upkeep      py tests/backend/test_upkeep.py tests/backend/test_memory.py
run operating   py tests/backend/test_operating.py
run evidence    py tests/backend/test_evidence.py
run search      py tests/backend/test_search.py
run invent      py tests/backend/test_invent.py
run talk        py tests/backend/test_talk.py
run kept        py tests/backend/test_kept.py
run gaps        py tests/backend/test_gaps.py
run parts       py tests/backend/test_open_parts.py
run ground      py tests/backend/test_fine_ground.py
run proving     py tests/backend/test_proving.py tests/backend/test_proving_reference.py
run industry    py tests/backend/test_industry.py tests/backend/test_shapes.py
bad=0
for f in tests/backend/test_*.py; do grep -q "^run .*$f" tools/check.sh || { bad=1; echo "FAILED  $f belongs to no group of tools/check.sh"; }; done
for i in "${!names[@]}"; do
  if wait "${pids[$i]}" && grep -q ' skipped' "$out/${names[$i]}"; then
    bad=1; printf 'SKIPPED %-10s %s\n' "${names[$i]}" "set CORTEXA_TEST_DATA to a folder that holds datasets/; without it this proves nothing"
  elif wait "${pids[$i]}"; then printf 'ok      %-10s %s\n' "${names[$i]}" "$(grep -E 'passed|kept|Tests' "$out/${names[$i]}" | tail -1 | sed 's/\x1b\[[0-9;]*m//g' | tr -s ' ')"
  else bad=1; printf 'FAILED  %s\n' "${names[$i]}"; tail -40 "$out/${names[$i]}" | sed 's/^/        /'; fi
done
rm -rf "$out"
exit $bad
