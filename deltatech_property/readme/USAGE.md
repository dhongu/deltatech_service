## Configuration

Fill in the coded lists under **Property → Configurations**: **Building Purpose**, **Acquisition Mode** and
**Region**. Each value has a **Row Code** and a **Name**; a sub-purpose has its main purpose as
**Parent**. In the fields that use these lists, values show as "code - name", and typing digits searches the
code.

![Building Purpose list with codes 10 Birouri, 1001 Sediu administrativ, 1002 Birouri închiriate, 20 Depozitare and 2001 Depozit logistic](../static/description/en/01_destinatii_cladire.png)

**Land Category** and **Building Category** have their own menus in the same place. Room usage types are in **Configurations → Room Usage**: set the **Category** of each type, it decides which building area total the room adds to; without it the room adds to none.

## Usage

### 1. Register the land

Open **Property → Information → Lands** and create a land. Fill in the region, owner, responsible, asset
number, address and coordinates, then in the **General** tab the **Location Type** (Intravilan or
Extravilan), **Tarla**, **Parcela cadastrală**, **Sector cadastral**, **Nr bloc fizic**, **Carte funciară**
and **Property Type**. The **Location** button opens Google Maps at the coordinates, in a new tab.

![Land form, General tab: location type Intravilan, tarla, cadastral parcel and land book highlighted, plus the Location button](../static/description/en/02_teren_general.png)

In the **Surfaces** tab, enter the **Surface** and the **Price** per m²: the **Total Price** is computed as
surface × price.

![Land Surfaces tab: Surface 2,400, Price 180 per m² and the computed Total Price 432,000](../static/description/en/03_teren_suprafete.png)

### 2. Register the building

Open **Property → Information → Buildings** and create a building. In the **General** tab pick the **Land**,
then **Purpose building** (main purpose) and **Purpose building for** (sub-purpose, filtered by the main
one). The same tab holds the commissioning date, parking spaces, occupants and the valuation figures.

![Building form, General tab: the Land, Purpose building and Purpose building for fields highlighted](../static/description/en/04_cladire_general.png)

The **Acquisition** tab records the **Acquisition Mode**, **Acquisition Date**, **Acquisition Document** and
**Property Value At Purchase**, with the building category and surface.

![Building Acquisition tab: acquisition mode, date, document and value at purchase highlighted](../static/description/en/05_cladire_achizitie.png)

In the **Structure** tab, choose the **Roof Structure** and add the countable **Features** (extinguishers,
hydrants, medical kits, air conditioning...) with their **Number** and an **Observation**.

![Building Structure tab: roof structure and the features list with extinguishers, hydrants, medical kits and air conditioning units](../static/description/en/06_cladire_dotari.png)

### 3. Add the rooms

In the building's **Rooms** tab, add each room with its **Number**, **Room usage type** and **Surface
area**; the total area shows below the list.

![Building Rooms tab with five rooms and their total area](../static/description/en/07_cladire_incaperi.png)

Open a room from **Property → Information → Rooms** to fill in its **Level**, **Surface Area**, **Height**,
**Perimeter** and **Floor Type**. Tick **Rented Room** to show the **Tenant** field.

![Room form: surface area, floor type, Rented Room and Tenant highlighted](../static/description/en/08_incapere.png)

In the room's **Surfaces** tab, enter the cleaning areas. The **Area of disinsection** is computed as
2 × surface + height × perimeter. The floor cleaning area cannot be greater than the room surface: saving
is refused.

![Room Surfaces tab: the computed Area of disinsection and the floor cleaning area highlighted](../static/description/en/09_incapere_suprafete.png)

### 4. Keep the tenant history

In the building's **History** tab, add a line per tenant with **From date**, **To date** (empty while the
lease runs) and a **Note**. The history is kept by hand.

![Building History tab with two tenants, their periods and contract notes](../static/description/en/10_cladire_istoric.png)

### 5. Review the rooms

In **Property → Information → Rooms**, group the list by **Usage** to see the number of rooms and the total
area of each usage type.

![Rooms list grouped by Usage, with the room count and the total area per group](../static/description/en/11_incaperi_grupate.png)
