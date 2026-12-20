    /* ======================================
       SEARCH FINANCIAL SUMMARY
    ====================================== */

    const searchInput =
        document.getElementById(
            "revenueSearch"
        );


    if (searchInput) {

        searchInput.addEventListener(
            "keyup",
            function () {

                const value =
                    this.value.toLowerCase();

                const rows =
                    document.querySelectorAll(
                        "#revenueTable tbody tr"
                    );


                rows.forEach(
                    function (row) {

                        const text =
                            row.innerText
                            .toLowerCase();

                        if (
                            text.includes(value)
                        ) {

                            row.style.display =
                                "";

                        } else {

                            row.style.display =
                                "none";

                        }

                    }
                );

            }
        );

    }


    /* ======================================
       CSV EXPORT
    ====================================== */

    function exportRevenueCSV() {

        const table =
            document.getElementById(
                "revenueTable"
            );


        if (!table) {

            alert(
                "No revenue data available."
            );

            return;

        }


        let csv = [];


        const rows =
            table.querySelectorAll(
                "tr"
            );


        rows.forEach(
            function (row) {

                const cols =
                    row.querySelectorAll(
                        "th, td"
                    );


                const rowData = [];


                cols.forEach(
                    function (col) {

                        let text =
                            col.innerText
                            .replace(
                                /"/g,
                                '""'
                            )
                            .replace(
                                /\n/g,
                                " "
                            )
                            .trim();


                        rowData.push(
                            '"' +
                            text +
                            '"'
                        );

                    }
                );


                csv.push(
                    rowData.join(",")
                );

            }
        );


        const blob =
            new Blob(
                [
                    csv.join("\n")
                ],
                {
                    type:
                        "text/csv;charset=utf-8;"
                }
            );


        const url =
            URL.createObjectURL(
                blob
            );


        const link =
            document.createElement(
                "a"
            );


        link.href = url;

        link.download =
            "revenue_report.csv";


        document.body.appendChild(
            link
        );


        link.click();


        document.body.removeChild(
            link
        );


        URL.revokeObjectURL(
            url
        );

    }
