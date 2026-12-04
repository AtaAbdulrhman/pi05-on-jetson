#!/usr/bin/env bash
# Check that the Jetson is ready: JetPack, GPU, Docker + NVIDIA runtime, disk, memory.
# Usage: bash scripts/check_jetson.sh
ok()   { echo "  [OK]   $*"; }
bad()  { echo "  [FIX]  $*"; FAIL=1; }
FAIL=0

echo "== JetPack / L4T"
if [ -f /etc/nv_tegra_release ]; then
  L4T=$(head -1 /etc/nv_tegra_release)
  echo "  $L4T"
  echo "$L4T" | grep -q "R36" && ok "L4T R36 = JetPack 6" || bad "This guide is for JetPack 6 (L4T R36)."
else
  bad "/etc/nv_tegra_release not found. Is this a Jetson?"
fi

echo "== Memory"
MEM_GB=$(awk '/MemTotal/ {printf "%d", $2/1024/1024}' /proc/meminfo)
echo "  RAM: ${MEM_GB} GB"
[ "$MEM_GB" -ge 30 ] && ok "enough for pi0.5 (needs ~ 10-16 GB free)" || bad "pi0.5 needs a 32 GB or 64 GB Orin."

echo "== Disk (home)"
FREE_GB=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9')
echo "  free: ${FREE_GB} GB"
[ "$FREE_GB" -ge 40 ] && ok "enough space" || bad "Free at least 40 GB (image ~ 15 GB + each model ~ 8-15 GB)."

echo "== Docker"
if command -v docker >/dev/null; then
  ok "docker found: $(docker --version)"
  # grep -q can stop docker info early and give a false error, so read all output first.
  if docker info 2>/dev/null | grep -i runtimes | grep -i nvidia >/dev/null; then
    ok "NVIDIA runtime is installed"
  else
    bad "NVIDIA runtime missing: sudo apt install nvidia-container-toolkit, then restart docker"
  fi
  groups | grep -qw docker && ok "user is in the docker group" || bad "sudo usermod -aG docker \$USER, then log out and in"
else
  bad "docker not found"
fi

echo "== Power mode"
if command -v nvpmodel >/dev/null; then
  nvpmodel -q 2>/dev/null | head -2 | sed 's/^/  /'
  echo "  (MAXN = full speed. Change with: sudo nvpmodel -m 0)"
fi

echo
[ "$FAIL" = 0 ] && echo "ALL GOOD" || echo "Fix the [FIX] lines above, then run this again."
