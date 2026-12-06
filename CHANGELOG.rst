==================================
borgui.borg_ui Release Notes
==================================

.. contents:: Topics

v2.0.0
======

Release Summary
---------------

TLS verification can no longer be turned off.

Breaking Changes
----------------

- Removed the ``insecure`` option from every module and from ``BorgUIClient``. The client always verifies the server certificate and hostname against the system trust store. Trust a private CA by adding it to the store or by setting ``SSL_CERT_FILE``. Playbooks that pass ``insecure`` must drop it, because Ansible rejects unknown module parameters.

v1.0.0
======

Release Summary
---------------

Initial release of the ``borgui.borg_ui`` Ansible collection.

New Modules
-----------

- ``borgui.borg_ui.borg_ui_repository`` - Manage borg-ui backup repositories
- ``borgui.borg_ui.borg_ui_schedule`` - Manage borg-ui scheduled backup jobs
- ``borgui.borg_ui.borg_ui_connection`` - Manage borg-ui SSH connections
- ``borgui.borg_ui.borg_ui_notification`` - Manage borg-ui notification channels
- ``borgui.borg_ui.borg_ui_backup`` - Trigger, monitor, and cancel backup runs
