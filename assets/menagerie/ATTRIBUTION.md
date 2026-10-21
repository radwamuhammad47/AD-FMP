# Vendored robot models

Source: MuJoCo Menagerie, https://github.com/google-deepmind/mujoco_menagerie
Commit: bf756430b615819654b640f321c71ba5c3ebeef8 (2025-11-24), copied from the local
robot_descriptions cache (~/.cache/robot_descriptions/mujoco_menagerie).
License: Apache-2.0 (see LICENSE in each folder). Files are unmodified copies.

- franka_fr3/   : Franka Research 3 arm (fr3.xml + meshes), derived by Menagerie from
                  frankaemika/franka_description.
- franka_hand/  : Franka Hand (hand.xml + only the 8 meshes it references), taken from
                  Menagerie's franka_emika_panda package. The FR3 ships with the same hand.

Modifications are applied programmatically at load time in src/environment.py (MjSpec),
never by editing these files. See that module for the list of changes.
