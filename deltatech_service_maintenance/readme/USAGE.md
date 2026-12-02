**Configuration**

1. *Service → Configuration → Work Center*: set the **Stock Location** (the availability of the
   parts on the service order is computed there) and the operation type; optionally the sale
   route used on the quotation lines. Set the work center and the responsible technician on the
   equipment and on the functional location.

   ![Work center Atelier Suceava with its stock location and operation type](static/description/en/01_centru_lucru.png)

2. *Service → Configuration → Order → Order Type*: the **Category** (Corrective or Preventive) and
   three options that decide the buttons of the order: **With Travel** (*Start Traveling*),
   **Can Delivered** (*Delivery for service*), **Can Ordered** (*Quotation*, *Sale Order*).

   ![Order type Intervenție la client, corrective, with travel, delivery and sale enabled](static/description/en/02_tip_comanda.png)

3. *Service → Configuration → Order → Operation*: code, name, standard **Duration** and the
   service **Product** that brings the operation on the quotation. Reasons and operating
   parameters are in the same menu.

   ![Operations with their duration and the labour product](static/description/en/03_operatii.png)

4. *Inventory → Configuration → Settings*, **Service** block: the operation types of the
   **Service delivery** (from a notification or a service order), the **Warranty delivery** and
   the **Recondition delivery**.

   ![Service block of the Inventory settings with the three delivery operation types](static/description/en/04_setari_livrari.png)

**Notification**

5. *Service → Service → Notification → New*: choose the **Equipment** (or the functional location);
   the customer, the responsible and the work center are filled in. Add the expected parts in
   **Components** and the operations in **Operations**. **Assign** sends the notification to the
   responsible, **Taking** assigns it to you. The icon next to each quantity shows the stock: green
   in the stock location, orange elsewhere in the company, red out of stock.

   ![New notification for equipment MF-0231 with the Assign and Taking buttons](static/description/en/05_sesizare_noua.png)

6. **Start** puts the notification *In Progress*: **Service Order** creates the service order from
   it, **Quotation** (defect finding) prepares the quotation directly, **Done** closes it.

   ![Notification in progress with the Service Order and Quotation buttons; the fuser is out of stock](static/description/en/06_sesizare_in_lucru.png)

**Service order**

7. The service order takes the equipment, customer, parts and operations of the notification.
   Choose the **Type**, save and **Acknowledge**. **Available State** shows whether the parts are in
   the stock location of the work center.

   ![Acknowledged service order with Start Traveling, Quotation and the availability state](static/description/en/07_comanda_confirmata.png)

8. **Quotation** creates the quotation for the customer: one line per part and one labour line per
   operation, with the duration as quantity. The **Sale Order** button of the order opens it again.

   ![Quotation with the parts and the labour lines of the operations](static/description/en/08_oferta_client.png)

9. **Start Traveling** and **Start Work** record the travel and start dates. The technician updates
   the parts and operations, ticks the state of the equipment in **Parameters** and describes the
   work, then presses **Work Done**.

   ![Service order in progress with the operating parameters ticked](static/description/en/09_comanda_in_lucru.png)

10. **Delivery for service** prepares the delivery of the parts, with the service delivery operation
    type and the order as source document, linked to the notification.

    ![Delivery of the parts linked to the notification](static/description/en/10_livrare_piese.png)

    Deliver the parts once: either with this delivery or with the delivery of the confirmed
    sale order, not both.

11. *Print → Service Order* and *Print → Handover report* print the order and the handover report
    for the customer signature; *Minutes of receipt* records the equipment received in the workshop.

    ![Printed service order](static/description/en/11_raport_comanda.png)

    ![Handover report with the signature fields](static/description/en/12_proces_verbal_predare.png)

12. **Done** on the order (sales users) completes it and marks its notification as done.

    ![Notification done, linked to its service order](static/description/en/13_sesizare_finalizata.png)

**Warranties and reconditions**

13. *Service → Service → Warranty → New*: choose the equipment (the sale order and the invoice of its
    serial number are found automatically), the responsible, then **Set in progress**, add the parts
    and **Request approval**. An approver presses **Approve** and can mark the **Clarifications**.

    ![Warranty waiting for approval with the Approve button and the clarifications status](static/description/en/14_garantie_aprobare.png)

14. **New delivery** prepares the delivery of the parts with the warranty delivery operation type;
    only warranty approvers can validate it. The validation writes the actual cost of the delivered
    parts on the warranty lines; **Set done** closes the warranty. *Reconditions* follow the same
    flow.

    ![Approved warranty with its delivery and the actual cost of the part](static/description/en/15_garantie_livrata.png)

15. The equipment form opens its **Notifications**, **Orders** and **Warranties**; the serial number
    has a **Warranties** button too.

    ![Equipment form with the Notifications, Orders and Warranties buttons](static/description/en/16_echipament_istoric_service.png)
