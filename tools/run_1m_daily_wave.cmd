@echo off
cd /d "C:\GAMES\project harmis"
python -u -m harmis.cinema_1m.daily_3per_channel_runner --wave %1 --upload
