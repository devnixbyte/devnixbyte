<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/nameplate-dark.svg">
  <img src="assets/nameplate-light.svg" width="100%" alt="Devender Singh. Looking for DevOps and Linux engineer roles. Delhi, India. Final-year CSE (Data Science) student, graduating mid-2027.">
</picture>

**[mcu-explorer](https://github.com/devnixbyte/mcu-explorer)** is an explorer for Marvel films and series. A nightly GitHub Actions job syncs the data, runs 154 tests and is meant to open a pull request for review.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/incident-dark.svg">
  <img src="assets/incident-light.svg" width="100%" alt="13 failed nightly runs of mcu-explorer, 9 to 21 December 2026, shown as 13 status lights. Runs 1 to 9, 9 to 17 December: pull request blocked. Runs 10 to 13, 18 to 21 December: tests broke. Not fixed yet.">
</picture>

<details>
<summary>Postmortem</summary>

**What happened.** 13 nightly runs failed, 9 to 21 December 2026.

**Cause.** Runs 1 to 9: GitHub Actions was not allowed to open pull requests, because the repo setting was off. Runs 10 to 13: Avengers: Doomsday was released, and five tests that read live data broke.

**Fix.** Turn on the setting and freeze the test data. As of 22 December, neither is done.

</details>

I run CachyOS (Arch-based) every day. I work with Linux, systemd, pacman, git and GitHub Actions.
