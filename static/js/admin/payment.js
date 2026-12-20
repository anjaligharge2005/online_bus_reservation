
/* ================================================= */
/* SEARCH */
/* ================================================= */

function searchPayments() {

    const input =
        document.getElementById("paymentSearch");

    const filter =
        input.value.toLowerCase().trim();

    const table =
        document.getElementById("paymentTable");

    if (!table) {
        return;
    }

    const rows =
        table
        .getElementsByTagName("tbody")[0]
        .getElementsByTagName("tr");

    for (let i = 0; i < rows.length; i++) {

        const text =
            rows[i].innerText.toLowerCase();

        rows[i].style.display =
            text.includes(filter) ? "" : "none";

    }

}


function clearPaymentSearch() {

    const input =
        document.getElementById("paymentSearch");

    input.value = "";

    searchPayments();

}


/* ================================================= */
/* REFRESH */
/* ================================================= */

function refreshPayments() {

    window.location.reload();

}


/* ================================================= */
/* VIEW PAYMENT */
/* ================================================= */

function viewPayment(
    id,
    pnr,
    customer,
    email,
    amount,
    method,
    transaction,
    status,
    date
) {

    document.getElementById("detailPaymentId").textContent =
        "#" + id;

    document.getElementById("detailPNR").textContent =
        pnr;

    document.getElementById("detailCustomer").textContent =
        customer;

    document.getElementById("detailEmail").textContent =
        email;

    document.getElementById("detailAmount").textContent =
        "₹" + parseFloat(amount || 0).toFixed(2);

    document.getElementById("detailMethod").textContent =
        method;

    document.getElementById("detailTransaction").textContent =
        transaction;

    document.getElementById("detailStatus").textContent =
        status;

    document.getElementById("detailDate").textContent =
        date;

    document
        .getElementById("paymentModal")
        .classList.add("show");

}


/* ================================================= */
/* RECEIPT */
/* ================================================= */

function showReceipt(
    id,
    pnr,
    customer,
    amount,
    method,
    transaction,
    status,
    date
) {

    document.getElementById("receiptPaymentId").textContent =
        "#" + id;

    document.getElementById("receiptPNR").textContent =
        pnr;

    document.getElementById("receiptCustomer").textContent =
        customer;

    document.getElementById("receiptAmount").textContent =
        "₹" + parseFloat(amount || 0).toFixed(2);

    document.getElementById("receiptMethod").textContent =
        method;

    document.getElementById("receiptTransaction").textContent =
        transaction;

    document.getElementById("receiptStatus").textContent =
        status;

    document.getElementById("receiptDate").textContent =
        date;

    document
        .getElementById("receiptModal")
        .classList.add("show");

}


/* ================================================= */
/* CLOSE MODAL */
/* ================================================= */

function closeModal(id) {

    document
        .getElementById(id)
        .classList.remove("show");

}


window.addEventListener("click", function(event) {

    if (event.target.classList.contains("modal")) {

        event.target.classList.remove("show");

    }

});


/* ================================================= */
/* PRINT PAYMENT */
/* ================================================= */

function printPayment(
    id,
    pnr,
    customer,
    amount,
    method,
    transaction,
    status,
    date
) {

    const receiptWindow =
        window.open("", "_blank", "width=700,height=700");

    receiptWindow.document.write(`

        <html>

        <head>

            <title>Payment Receipt - ${pnr}</title>

            <style>

                body {
                    font-family: Arial, sans-serif;
                    padding: 40px;
                    color: #1e293b;
                }

                .receipt {
                    max-width: 600px;
                    margin: auto;
                    border: 1px solid #ddd;
                    padding: 30px;
                    border-radius: 12px;
                }

                h1 {
                    color: #0b3b82;
                    text-align: center;
                }

                .subtitle {
                    text-align: center;
                    color: #777;
                    margin-bottom: 25px;
                }

                .row {
                    display: flex;
                    justify-content: space-between;
                    padding: 12px 0;
                    border-bottom: 1px solid #eee;
                }

                .total {
                    font-size: 20px;
                    font-weight: bold;
                    color: #14804a;
                    margin-top: 20px;
                    display: flex;
                    justify-content: space-between;
                }

            </style>

        </head>

        <body>

            <div class="receipt">

                <h1>🚌 Online Bus Reservation</h1>

                <div class="subtitle">
                    Payment Receipt
                </div>

                <div class="row">
                    <span>Payment ID</span>
                    <strong>#${id}</strong>
                </div>

                <div class="row">
                    <span>PNR</span>
                    <strong>${pnr}</strong>
                </div>

                <div class="row">
                    <span>Customer</span>
                    <strong>${customer}</strong>
                </div>

                <div class="row">
                    <span>Payment Method</span>
                    <strong>${method}</strong>
                </div>

                <div class="row">
                    <span>Transaction</span>
                    <strong>${transaction}</strong>
                </div>

                <div class="row">
                    <span>Status</span>
                    <strong>${status}</strong>
                </div>

                <div class="row">
                    <span>Payment Date</span>
                    <strong>${date}</strong>
                </div>

                <div class="total">

                    <span>Total Paid</span>

                    <span>
                        ₹${parseFloat(amount || 0).toFixed(2)}
                    </span>

                </div>

            </div>

            <script>

                window.onload = function() {

                    window.print();

                };

            <\/script>

        </body>

        </html>

    `);

    receiptWindow.document.close();

}


/* ================================================= */
/* PRINT RECEIPT MODAL */
/* ================================================= */

function printReceipt() {

    const content =
        document.getElementById("receiptContent").innerHTML;

    const printWindow =
        window.open("", "_blank", "width=700,height=700");

    printWindow.document.write(`

        <html>

        <head>

            <title>Payment Receipt</title>

            <style>

                body {
                    font-family: Arial, sans-serif;
                    padding: 40px;
                }

                .receipt {
                    max-width: 600px;
                    margin: auto;
                }

                .receipt-header {
                    text-align: center;
                    border-bottom: 2px dashed #ddd;
                    padding-bottom: 20px;
                }

                .receipt-row {
                    display: flex;
                    justify-content: space-between;
                    padding: 12px 0;
                    border-bottom: 1px solid #eee;
                }

                .receipt-total {
                    margin-top: 20px;
                    padding-top: 15px;
                    border-top: 2px solid #222;
                    display: flex;
                    justify-content: space-between;
                    font-size: 20px;
                    font-weight: bold;
                }

            </style>

        </head>

        <body>

            <div class="receipt">

                ${content}

            </div>

            <script>

                window.onload = function() {

                    window.print();

                };

            <\/script>

        </body>

        </html>

    `);

    printWindow.document.close();

}


/* ================================================= */
/* CSV EXPORT */
/* ================================================= */

function exportCSV() {

    const table =
        document.getElementById("paymentTable");

    if (!table) {
        alert("No payment records available.");
        return;
    }

    const rows =
        table.querySelectorAll("tr");

    let csv = [];

    rows.forEach(function(row) {

        const cols =
            row.querySelectorAll("th, td");

        let data = [];

        cols.forEach(function(col) {

            let text =
                col.innerText
                .replace(/\n/g, " ")
                .replace(/"/g, '""')
                .trim();

            data.push('"' + text + '"');

        });

        csv.push(data.join(","));

    });

    const blob =
        new Blob(
            [csv.join("\n")],
            {type: "text/csv;charset=utf-8;"}
        );

    const url =
        URL.createObjectURL(blob);

    const link =
        document.createElement("a");

    link.href = url;

    link.download =
        "payment_records.csv";

    link.click();

    URL.revokeObjectURL(url);

}


/* ================================================= */
/* EXCEL EXPORT */
/* ================================================= */

function exportExcel() {

    const table =
        document.getElementById("paymentTable");

    if (!table) {
        alert("No payment records available.");
        return;
    }

    const html =
        table.outerHTML;

    const excelFile = `
        <html xmlns:x="urn:schemas-microsoft-com:office:excel">
        <head>
            <meta charset="UTF-8">
        </head>
        <body>
            ${html}
        </body>
        </html>
    `;

    const blob =
        new Blob(
            [excelFile],
            {
                type:
                "application/vnd.ms-excel"
            }
        );

    const url =
        URL.createObjectURL(blob);

    const link =
        document.createElement("a");

    link.href = url;

    link.download =
        "payment_records.xls";

    link.click();

    URL.revokeObjectURL(url);

}


/* ================================================= */
/* REFUND */
/* ================================================= */

function refundPayment(paymentId, pnr) {

    const confirmed = confirm(
        "Are you sure you want to process refund for PNR " + pnr + "?"
    );

    if (!confirmed) {
        return;
    }

    fetch("{{ url_for('admin.process_payment_refund') }}", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            payment_id: paymentId
        })
    })
    .then(response => response.json())
    .then(data => {

        if (data.success) {

            alert(
                "Refund Successful!\n\n" +
                "PNR: " + pnr + "\n" +
                "Refund Amount: ₹" + data.refund_amount
            );

            window.location.reload();

        } else {

            alert(
                "Refund Failed!\n\n" +
                (data.message || "Unable to process refund.")
            );

        }

    })
    .catch(error => {

        console.error("Refund Error:", error);

        alert(
            "Refund Failed!\n\n" +
            "Server error occurred."
        );

    });
}
/* ================================================= */
/* PAYMENT ACTION BUTTONS */
/* ================================================= */

document.addEventListener("DOMContentLoaded", function () {

    const buttons =
        document.querySelectorAll(".payment-action");

    buttons.forEach(function (button) {

        button.addEventListener("click", function () {

            const data = {
                id: this.dataset.paymentId,
                pnr: this.dataset.pnr,
                customer: this.dataset.customer,
                email: this.dataset.email,
                amount: this.dataset.amount,
                method: this.dataset.method,
                transaction: this.dataset.transaction,
                status: this.dataset.status,
                date: this.dataset.date
            };

            const action = this.dataset.action;


            /* VIEW */

            if (action === "view") {

                viewPayment(
                    data.id,
                    data.pnr,
                    data.customer,
                    data.email,
                    data.amount,
                    data.method,
                    data.transaction,
                    data.status,
                    data.date
                );

            }


            /* RECEIPT */

            else if (action === "receipt") {

                showReceipt(
                    data.id,
                    data.pnr,
                    data.customer,
                    data.amount,
                    data.method,
                    data.transaction,
                    data.status,
                    data.date
                );

            }


            /* PRINT */

            else if (action === "print") {

                printPayment(
                    data.id,
                    data.pnr,
                    data.customer,
                    data.amount,
                    data.method,
                    data.transaction,
                    data.status,
                    data.date
                );

            }

        });

    });


    /* ================= REFUND ================= */

    const refundButtons =
        document.querySelectorAll(".payment-refund");

    refundButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const paymentId =
                this.dataset.paymentId;

            const pnr =
                this.dataset.pnr;

            refundPayment(
                paymentId,
                pnr
            );

        });

    });

});
