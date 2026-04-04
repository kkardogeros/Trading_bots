Τρέχουσα τελική κατάσταση

Έχεις πλέον:

- ενιαία δομή στο VPS κάτω από /root/trading_bots
- GitHub repo ως central source of truth
- local clone για δουλειά από VS Code
- dev / main branch model
- SSH-based Git access σε Mac και VPS
- 2 systemd services για τα bots
- auto-start on reboot και για τα δύο
- clean git state στο VPS

Τα services που είναι πλέον ενεργά

- binance-sui-bot
- binance-sui-momentum-bot

Και τα δύο είναι enabled, άρα θα ξεκινούν αυτόματα μετά από reboot.

Το workflow σου από εδώ και πέρα

Development στο Mac / VS Code
- git checkout dev
- git add .
- git commit -m "..."
- git push

Promote σε production
- git checkout main
- git pull
- git merge dev
- git push

Deploy στο VPS
- ssh root@168.119.127.42
- cd /root/trading_bots
- git pull
- systemctl restart binance-sui-bot
- systemctl restart binance-sui-momentum-bot
- systemctl status binance-sui-bot
- systemctl status binance-sui-momentum-bot

Ισχυρή επιχειρησιακή σύσταση

Μην κάνεις πλέον code edits απευθείας στο VPS, εκτός αν είναι emergency hotfix.

Το νέο operating model πρέπει να είναι:
- VS Code local → GitHub → VPS pull + restart

Έτσι κρατάς:
- traceability
- rollback δυνατότητα
- καθαρό production flow
- λιγότερα production errors