function searchBookings() {

    const input =
        document.getElementById("bookingSearch");

    const filter =
        input.value.toLowerCase().trim();

    const table =
        document.getElementById("bookingTable");

    if (!table) {
        return;
    }

    const rows =
        table.getElementsByTagName("tbody")[0]
             .getElementsByTagName("tr");

    for (let i = 0; i < rows.length; i++) {

        const text =
            rows[i].innerText.toLowerCase();

        if (text.includes(filter)) {

            rows[i].style.display = "";

        } else {

            rows[i].style.display = "none";

        }

    }

}


function clearSearch() {

    const input =
        document.getElementById("bookingSearch");

    input.value = "";

    searchBookings();

}

