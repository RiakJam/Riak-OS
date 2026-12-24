from riak_os.installer_prep import InstallerPrep, PCProfile


def _profile(**kw):
    base = dict(
        cpu_arch="x86_64", firmware="uefi", boot_mode="uefi",
        disk_layout="gpt", encryption=False, free_space_gb=40,
        backup_on_external=True, target_disk_id="/dev/sda",
        destructive_install_confirmed=True,
    )
    base.update(kw)
    return PCProfile(**base)


def test_check_pc_rejects_non_x86_64():
    r = InstallerPrep(_profile(cpu_arch="arm64")).check_pc()
    assert not r.ok


def test_backup_must_be_external():
    r = InstallerPrep(_profile(backup_on_external=False)).backup_and_choose()
    assert not r.ok


def test_confirmation_required():
    r = InstallerPrep(_profile(destructive_install_confirmed=False)).backup_and_choose()
    assert not r.ok


def test_full_prep_passes():
    results = InstallerPrep(_profile()).run_preparation(
        image_verified=True, fallback_preserved=True
    )
    assert all(r.ok for r in results)