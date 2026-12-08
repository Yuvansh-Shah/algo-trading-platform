@echo off
rem Creates four weekday Task Scheduler jobs for the archive (PC clock must be on IST).
rem 09:35 = first snapshot with today's data (logged-out NSE data is 15 min late, so 09:20 still
rem shows yesterday); 12:30 = midday; 15:06 = right after tv_rating_swing / momentum_rotation decide
rem (15:05 / 15:10); 15:50 = close, also writes today's 5m bars and Telegram posts.
rem Remove later with: schtasks /Delete /TN algo-archive-0935 /F   (and 1230, 1506, 1550)
set "JOB=\"%~dp0archive_capture.cmd\""
schtasks /Create /F /TN algo-archive-0935 /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 09:35 /TR %JOB%
schtasks /Create /F /TN algo-archive-1230 /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 12:30 /TR %JOB%
schtasks /Create /F /TN algo-archive-1506 /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 15:06 /TR %JOB%
schtasks /Create /F /TN algo-archive-1550 /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 15:50 /TR %JOB%
