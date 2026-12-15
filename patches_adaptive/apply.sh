#!/usr/bin/env bash
# Запуск из корня репозитория: bash patches_adaptive/apply.sh
set -e
for p in patches_adaptive/[0-9][0-9].patch; do
  n=$(basename "$p" .patch)
  git apply --index "$p"
  git commit -F "patches_adaptive/$n.msg"
done
