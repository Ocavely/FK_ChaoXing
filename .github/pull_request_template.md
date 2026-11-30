## Summary

Describe the problem and the behavior changed by this pull request.

## Validation

- [ ] `python -X utf8 -m compileall -q main.py app.py serve.py api webapp tests`
- [ ] `python -X utf8 -m unittest discover -s tests -q`
- [ ] Relevant WebUI or desktop flow was exercised manually

## Safety

- [ ] No `.env`, account credentials, cookies, API keys, runtime databases, logs, or generated binaries are included
- [ ] WebUI scheduling remains fixed to `Asia/Shanghai`
- [ ] Desktop changes do not add WebUI login, multi-user, multi-profile, or scheduling features
