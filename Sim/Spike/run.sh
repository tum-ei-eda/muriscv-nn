#!/bin/bash
#
# Copyright (C) 2021-2022 Chair of Electronic Design Automation, TUM.
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the License); you may
# not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an AS IS BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

# run.sh <elf> <architecture> [VLEN ELEN] [application arguments...]
set -euo pipefail

die() { echo "Spike: $*" >&2; exit 1; }
(( $# >= 2 )) || die "expected an ELF path and architecture"
elf=$1
arch=$2
vlen=${3:-}
elen=${4:-}
bin="$(dirname "${BASH_SOURCE[0]}")/bin"

case "$arch" in
  rv32gc|rv32gcp|rv32gcv) abi=ilp32d ;;
  rv64gc) abi=lp64d ;;
  rv32im|rv32imv|rv32imzve32x|rv32im_zicsr_zifencei_zve32x|rv32im_zicsr_zifencei_zve32x_zve64x) abi=ilp32 ;;
  *) die "unsupported architecture '$arch'" ;;
esac

isa=$arch
case "$arch" in
  rv32gcv|rv32imv|*zve*)
    case "$vlen" in 64|128|256|512|1024|2048|4096) ;; *) die "unsupported VLEN '$vlen' for $arch" ;; esac
    case "$elen" in 32|64) ;; *) die "unsupported ELEN '$elen' for $arch" ;; esac
    if [[ $arch == rv32gcv ]]; then
      [[ $elen == 64 && $vlen -ge 128 ]] || die "full V requires ELEN 64 and VLEN >= 128"
    else
      [[ $arch != *zve64x || $elen == 64 ]] || die "$arch requires ELEN 64"
      isa="rv32im_zicsr_zifencei_zve${elen}x"
    fi
    isa+="_zvl${vlen}b" ;;
  rv32im) isa+="_zicsr_zifencei" ;;
esac

exec "$bin/spike" "--isa=${isa}_zicntr_zihpm" "$bin/pk_$abi" "$elf" "${@:5}"
