1. In *Service > Configuration > Services Agreement Type*, tick *Allows non-billable
   deliveries* on the types whose agreements cover deliveries of consumables.

   ![Agreement type form with the Allows non-billable deliveries checkbox ticked and highlighted](static/description/en/01_tip_contract_livrari.png)

2. Assign the service agreement on the equipment (*Service > Master data > Equipment*, button
   *Add to Agreement*). The *Contract Service*, *Address* and *Contact Person* of the equipment
   are passed on to the documents opened from its *Notifications* and *Orders* buttons.

   ![Equipment form with Contract Service, Address, Contact Person and the Notifications button highlighted](static/description/en/02_echipament_contract.png)

3. Create a notification for the equipment: the *Service Agreement* field is filled in
   from the equipment and cannot be changed on the notification.

   ![Notification with the equipment, the Service Agreement taken from it and the address highlighted](static/description/en/03_sesizare_contract.png)

   In *Service > Service > Notification*, the *Service Agreement* column is optional: show it
   from the optional columns toggle of the list.

   ![Notification list with the Service Agreement column shown](static/description/en/04_sesizari_coloana_contract.png)

4. On a notification with the *Delivery* category, use *New Delivery* to prepare the
   delivery; the button is hidden when the agreement type does not allow deliveries.

   ![Delivery notification with the New Delivery button, the Delivery category and the agreement highlighted](static/description/en/05_sesizare_livrare.png)

   The button opens a new delivery filled in from the notification: delivery address, source
   document, notification and the products of the *Components* tab.

   ![Delivery created from the notification, with delivery address, source document and notification highlighted](static/description/en/06_livrare_nefacturabila.png)

   Once the delivery exists, it is shown in the *Consumables* field and the button disappears.

   ![Notification after the delivery: the Consumables field shows the delivery and New Delivery is gone](static/description/en/07_sesizare_cu_livrare.png)

   On an equipment whose agreement type does not allow non-billable deliveries, the button
   is not offered.

   ![Delivery notification on an agreement of a type without non-billable deliveries: no New Delivery button](static/description/en/08_sesizare_fara_livrare.png)

5. Create the service order from the notification or from the equipment: it receives
   the same service agreement.

   ![Service order created from the notification, with the Notification and Service Agreement fields highlighted](static/description/en/09_comanda_contract.png)
