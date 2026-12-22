```console
$ ssh devnixbyte@github.com

  Devender Singh
  Looking for: DevOps / Linux engineer work
  Based in:    Delhi, India

$ systemctl status devender
● devender.service - Final-year CSE student who runs Linux
     Loaded: loaded (/etc/systemd/system/devender.service)
     Active: active (running), graduating mid-2027
     Status: "Fixing a pipeline I broke. Details below."
```

I run CachyOS as my daily system. When something on it breaks, I'm also the support team.

### `$ ls ~/projects`

**[mcu-explorer](https://github.com/devnixbyte/mcu-explorer)**: an explorer for Marvel films and series. A GitHub Actions job syncs the data every night, runs 154 tests, and opens a pull request so a person checks the changes before they go in.

### `$ journalctl -p err`

```console
Dec 09 refresh-data: Actions is not permitted to create or
                     approve pull requests.
Dec 18 refresh-data: expected 'yfnsm-season-2' to be
                     'avengers-doomsday'
```

<details>
<summary><b>One nightly job, two failures, 13 red runs</b></summary>
<br>

**9 to 17 December.** The sync worked, the tests passed and the branch was pushed. Then GitHub refused to open the pull request, because the repo setting that lets Actions create one was off.

**18 to 21 December.** *Avengers: Doomsday* came out. The sync correctly marked it as released, and five tests that expected it to be upcoming failed. The code was fine. The tests were reading live data.

**The fix.** Turn on the setting, and give the tests a frozen copy of the data so a release date can't break them.

**What I took from it.** The second bug was hiding behind the first. And a nightly job that fails quietly for 13 days needs an alert, not just a red icon.

**Status:** cause found, fix in progress.

</details>

### `$ cat /etc/devender.conf`

```ini
[daily]
os       = CachyOS (Arch-based)
init     = systemd
packages = pacman
ci       = GitHub Actions
vcs      = git
```

### `$ whoami --contact`

[YOUR_EMAIL](mailto:YOUR_EMAIL) · [LinkedIn](YOUR_LINKEDIN_URL)
