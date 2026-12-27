#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
URL="https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip"
# Published for UCI's older URL of this zip (Hugging Face sms_spam metadata)
SHA="1587ea43e58e82b14ff1f5425c88e17f8496bfcdb67a583dbff9eefaf9963ce3"
mkdir -p data
curl --fail --location --proto '=https' -o data/sms.zip "$URL"
echo "$SHA  data/sms.zip" | sha256sum -c -
python3 -c 'import zipfile; zipfile.ZipFile("data/sms.zip").extract("SMSSpamCollection", "data")'
wc -l data/SMSSpamCollection
