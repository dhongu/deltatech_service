Only users with the *Service / Manager* role can create cycles and date ranges.

**Step 1 — Open the cycles**

Go to **Service → Configuration → Cycle** and click **New**.

![Service Cycle list with the Monthly, Quarterly and Yearly cycles and the New button highlighted](static/description/en/01_cicluri.png)

**Step 2 — Fill in the cycle**

Enter the **Cycle** name and the **Value**, choose the **Unit Of Measure** (*Day*, *Week*, *Month* or
*Year*) and save. The unit is required: without it, Odoo does not save the cycle.

![New cycle with a name and a value, the empty Unit Of Measure field marked as missing](static/description/en/02_ciclu_fara_unitate.png)

**Step 3 — Generate the monthly date ranges**

Go to **Service → Configuration → Date Ranges**. If the list is empty, create the range of the first month and name it like `2026/01`. Select a
row, then click **Actions → Generate Date Range**.

![Date Ranges list with one row selected and the Actions menu showing Generate Date Range](static/description/en/03_actiune_generare.png)

The action creates the monthly ranges of the current year, named like `2026/01`. It skips names that
already exist, including archived ones.

![Date Ranges list with the twelve monthly ranges of the year](static/description/en/04_intervale_generate.png)
