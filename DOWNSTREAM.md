# Downstream fork

This fork exists only to let Cerebro install django-redshift-backend 5.0.0 with Django 5.2:
upstream's 5.0.0 declares `django<5.2`, and pip consumers of Cerebro can't override that.

- `master` mirrors upstream. Keep it in sync with "Sync fork" or `gh repo sync`; never commit to it.
- `downstream` is upstream's `5.0.0` tag plus the widened Django requirement and Django 5.2's
  commit hooks (`on_commit(func, robust)`, `(sids, func, robust)` triples) in the vendored
  `BaseDatabaseWrapper`. Without them, `transaction.on_commit()` raises `TypeError`, which breaks
  every RunPython migration on this backend under django-cacheops. Releases are tags named
  `<upstream version>+downstream.<n>`; setuptools-scm reads the version from them.
- Actions are disabled on this fork, and upstream's workflows are removed from `downstream`, so tags
  never try to publish to PyPI. Cerebro's `watch-redshift-backend.yml` opens an issue there when
  upstream publishes a new release.

Archive this fork once upstream publishes a release that supports the Django version Cerebro runs.
