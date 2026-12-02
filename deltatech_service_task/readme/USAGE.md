**Configuration**

1. *Service → Configuration → Maintenance Types*: the list of maintenance types (for example a
   spring and an autumn service), edited directly in the table.

   ![Maintenance types: spring service, autumn service and intermediate intervention](static/description/en/01_tipuri_mentenanta.png)

2. *Service → Configuration → Equipment Type*: in the *Parts*, *Checks* and *Measurements* tabs, the
   **Maintenance Types** column tags the operations done only in some services. Untagged operations
   are done in all of them. The equipment takes the operations and their tags from its type; the tags
   can be adjusted on each equipment.

   ![Equipment type with the checks tagged by maintenance type](static/description/en/02_sablon_tip_echipament.png)

**Service visit**

3. *Project → Tasks → New*: set the **Functional Location** (the customer is filled in), the
   **Maintenance Type** and the assignees. **Team** lists the employees of the assignees; employees
   without a user can be added and are kept. Add one sub-task per equipment in the *Sub-tasks* tab:
   new sub-tasks take the maintenance type of their parent.

   ![Parent task with the functional location, the maintenance type and the team](static/description/en/03_lucrare_parinte.png)

4. On each sub-task, choose the **Service Equipment** (the list follows the functional location).
   Its parts, checks and measurements are copied to the task, only those of the task maintenance type
   and the untagged ones. Changing the equipment replaces the list; changing the maintenance type
   filters it again only while nothing has been ticked, measured or noted.

   ![Sub-task with the equipment and the parts of the autumn service](static/description/en/04_subsarcina_piese.png)

5. The technician ticks **Is OK** or **Not Applicable** on each check and writes a **Note** where
   needed. Rows cannot be added or removed: the list comes from the equipment.

   ![Checks ticked, with a technician note](static/description/en/05_subsarcina_verificari.png)

6. In the **Measurements** tab, the technician enters the **Value** of each measurement; the unit
   comes from the measurement.

   ![Measurements with their values and units](static/description/en/06_subsarcina_masuratori.png)

7. *Print → Equipment Service Report* on the parent task prints the report: the task and each
   sub-task with an equipment on its own page, with the status of each line (*OK*, *Not OK*, *N/A*)
   or its value. A line left unticked prints as *Not OK*.

   ![Service report with one page per equipment](static/description/en/07_raport_service.png)

**Equipment history**

8. The **Tasks**, **Parts**, **Checks** and **Measurements** buttons of the equipment show the counts
   and open the records of all its tasks.

   ![Equipment form with the history buttons](static/description/en/08_echipament_istoric.png)

   ![Check history of the equipment across its tasks](static/description/en/09_istoric_verificari.png)
