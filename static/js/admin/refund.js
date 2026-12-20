
/* =====================================================
   SEARCH
===================================================== */

function searchRefunds() {

    const input =
        document.getElementById("refundSearch")
        .value
        .toLowerCase();

    const rows =
        document.querySelectorAll(
            "#refundTable tbody tr"
        );

    rows.forEach(function(row) {

        const text =
            row.innerText.toLowerCase();

        row.style.display =
            text.includes(input)
                ? ""
                : "none";

    });

}


/* =====================================================
   VIEW REFUND
===================================================== */

document.addEventListener(
    "DOMContentLoaded",
    function() {

        const buttons =
            document.querySelectorAll(
                ".refund-view"
            );

        buttons.forEach(function(button) {

            button.addEventListener(
                "click",
                function() {

                    document.getElementById(
                        "modalRefundId"
                    ).textContent =
                        this.dataset.refundId;

                    document.getElementById(
                        "modalPNR"
                    ).textContent =
                        this.dataset.pnr;

                    document.getElementById(
                        "modalCustomer"
                    ).textContent =
                        this.dataset.customer;

                    document.getElementById(
                        "modalEmail"
                    ).textContent =
                        this.dataset.email;

                    document.getElementById(
                        "modalOriginal"
                    ).textContent =
                        "₹" +
                        parseFloat(
                            this.dataset.original
                        ).toFixed(2);

                    document.getElementById(
                        "modalCharge"
                    ).textContent =
                        "₹" +
                        parseFloat(
                            this.dataset.charge
                        ).toFixed(2);

                    document.getElementById(
                        "modalRefund"
                    ).textContent =
                        "₹" +
                        parseFloat(
                            this.dataset.refund
                        ).toFixed(2);

                    document.getElementById(
                        "modalStatus"
                    ).textContent =
                        this.dataset.status;

                    document.getElementById(
                        "modalDate"
                    ).textContent =
                        this.dataset.date;

                    document.getElementById(
                        "refundModal"
                    ).style.display =
                        "flex";

                }
            );

        });

    }
);


/* =====================================================
   CLOSE MODAL
===================================================== */

function closeRefundModal() {

    document.getElementById(
        "refundModal"
    ).style.display = "none";

}


window.addEventListener(
    "click",
    function(event) {

        const modal =
            document.getElementById(
                "refundModal"
            );

        if (event.target === modal) {
            closeRefundModal();
        }

    }
);


/* =====================================================
   PRINT REFUND
===================================================== */

function printRefund(
    refundId,
    pnr,
    customer,
    originalAmount,
    charge,
    refundAmount,
    status,
    date
) {

    const printWindow =
        window.open(
            "",
            "_blank",
            "width=800,height=700"
        );

    printWindow.document.write(`

        <!DOCTYPE html>

        <html>

        <head>

            <title>Refund Receipt - ${pnr}</title>

            <style>

                body {
                    font-family: Arial;
                    padding: 40px;
                    color: #222;
                }

                .receipt {
                    max-width: 700px;
                    margin: auto;
                    border: 1px solid #ddd;
                    padding: 30px;
                    border-radius: 12px;
                }

                h1 {
                    color: #0b2d66;
                    margin-bottom: 5px;
                }

                .subtitle {
                    color: #777;
                    margin-bottom: 25px;
                }

                .row {
                    display: flex;
                    justify-content: space-between;
                    padding: 12px 0;
                    border-bottom: 1px solid #eee;
                }

                .refund {
                    color: #16803c;
                    font-size: 20px;
                    font-weight: bold;
                }

                .status {
                    color: #16803c;
                    font-weight: bold;
                }

                .footer {
                    margin-top: 30px;
                    color: #777;
                    font-size: 12px;
                    text-align: center;
                }

            </style>

        </head>


        <body>

            <div class="receipt">

                <h1>
                    🚌 Online Bus Reservation
                </h1>

                <div class="subtitle">
                    Refund Receipt
                </div>

                <div class="row">
                    <strong>Refund ID</strong>
                    <span>#${refundId}</span>
                </div>

                <div class="row">
                    <strong>PNR</strong>
                    <span>${pnr}</span>
                </div>

                <div class="row">
                    <strong>Customer</strong>
                    <span>${customer}</span>
                </div>

                <div class="row">
                    <strong>Original Amount</strong>
                    <span>₹${parseFloat(originalAmount).toFixed(2)}</span>
                </div>

                <div class="row">
                    <strong>Cancellation Charge</strong>
                    <span>₹${parseFloat(charge).toFixed(2)}</span>
                </div>

                <div class="row">
                    <strong>Refund Amount</strong>
                    <span class="refund">
                        ₹${parseFloat(refundAmount).toFixed(2)}
                    </span>
                </div>

                <div class="row">
                    <strong>Status</strong>
                    <span class="status">
                        ${status}
                    </span>
                </div>

                <div class="row">
                    <strong>Refund Date</strong>
                    <span>${date}</span>
                </div>

                <div class="footer">
                    This is a system-generated refund receipt.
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

    printWindow.document.close();

}


/* =====================================================
   EXPORT CSV
===================================================== */

function exportRefundsCSV() {

    const table =
        document.getElementById(
            "refundTable"
        );

    if (!table) {

        alert(
            "No refund records available."
        );

        return;

    }


    let csv = [];


    const rows =
        table.querySelectorAll("tr");


    rows.forEach(function(row) {

        const cols =
            row.querySelectorAll(
                "th, td"
            );

        const rowData = [];


        cols.forEach(function(col) {

            let text =
                col.innerText
                    .replace(/,/g, " ")
                    .replace(/\n/g, " ")
                    .trim();

            rowData.push(
                `"${text}"`
            );

        });


        csv.push(
            rowData.join(",")
        );

    });


    const blob =
        new Blob(
            [csv.join("\n")],
            {
                type:
                    "text/csv;charset=utf-8;"
            }
        );


    const url =
        URL.createObjectURL(blob);


    const link =
        document.createElement("a");


    link.href = url;

    link.download =
        "refunds_report.csv";


    document.body.appendChild(link);

    link.click();

    document.body.removeChild(link);

    URL.revokeObjectURL(url);

}

let currentRefundBookingId = null;

// OPEN EDIT REFUND STATUS MODAL
document.querySelectorAll(".edit-refund-btn").forEach(button => {
    button.addEventListener("click", function () {
        currentRefundBookingId = this.dataset.bookingId;

        if (!currentRefundBookingId) {
            alert("Booking ID is missing. Check the refund database query and button.");
            return;
        }

        document.getElementById("editRefundBookingId").textContent =
            currentRefundBookingId;

        document.getElementById("editRefundStatus").value =
            (this.dataset.status || "PENDING").toUpperCase();

        document.getElementById("refundStatusMessage").textContent = "";

        document.getElementById("editRefundModal").style.display = "flex";
    });
});

// CLOSE EDIT MODAL
function closeEditRefundModal() {
    document.getElementById("editRefundModal").style.display = "none";
}

// SAVE REFUND STATUS
async function saveRefundStatus() {
    const status = document.getElementById("editRefundStatus").value;
    const message = document.getElementById("refundStatusMessage");

    if (!currentRefundBookingId) {
        message.textContent = "Booking ID is missing.";
        return;
    }

    message.textContent = "Updating refund status...";

    try {
        const response = await fetch(
            "{{ url_for('admin.update_refund_status') }}",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    booking_id: currentRefundBookingId,
                    status: status
                })
            }
        );

        const result = await response.json();

        if (!response.ok || !result.success) {
            message.textContent =
                result.message || "Unable to update refund status.";
            return;
        }

        message.textContent = "Refund status updated successfully.";

        setTimeout(() => {
            window.location.reload();
        }, 800);

    } catch (error) {
        console.error("Refund status update error:", error);
        message.textContent = "Server connection failed. Check the Flask terminal.";
    }
}
