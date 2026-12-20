document.addEventListener("DOMContentLoaded", function () {

    /* =========================================
       READ ANALYTICS DATA FROM FLASK
    ========================================= */

    let analyticsData = {};

    try {
        const dataElement = document.getElementById("analytics-data");

        if (dataElement) {
            analyticsData = JSON.parse(dataElement.textContent || "{}");
        }

    } catch (error) {
        console.error("Unable to read analytics data:", error);
    }


    /* =========================================
       HELPER FUNCTIONS
    ========================================= */

    function getNumber(...values) {

        for (const value of values) {
            if (value !== undefined && value !== null && value !== "") {
                const number = Number(value);

                if (Number.isFinite(number)) {
                    return number;
                }
            }
        }

        return 0;
    }


    function formatMoney(value) {

        return "₹" + getNumber(value).toLocaleString("en-IN", {
            minimumFractionDigits: 2,
            maximumFractionDigits: 2
        });

    }


    function setText(id, value) {

        const element = document.getElementById(id);

        if (element) {
            element.textContent = value;
        }

    }


    function setWidth(id, percentage) {

        const element = document.getElementById(id);

        if (element) {
            const safePercentage = Math.max(
                0,
                Math.min(100, percentage)
            );

            element.style.width = safePercentage + "%";
        }

    }


    function calculatePercentage(value, total) {

        if (total <= 0) {
            return 0;
        }

        return (value / total) * 100;

    }


    /* =========================================
       NORMALIZE BACKEND DATA

       Supports both:
       users / total_users
       bookings / total_bookings
       revenue / gross_revenue
    ========================================= */

    const users = getNumber(
        analyticsData.users,
        analyticsData.total_users
    );

    const bookings = getNumber(
        analyticsData.bookings,
        analyticsData.total_bookings
    );

    const revenue = getNumber(
        analyticsData.revenue,
        analyticsData.gross_revenue
    );

    const profit = getNumber(
        analyticsData.profit,
        analyticsData.admin_profit
    );

    const refunds = getNumber(
        analyticsData.refunds,
        analyticsData.total_refunds
    );

    const confirmed = getNumber(
        analyticsData.confirmed,
        analyticsData.confirmed_bookings
    );

    const completed = getNumber(
        analyticsData.completed,
        analyticsData.completed_bookings
    );

    const cancelled = getNumber(
        analyticsData.cancelled,
        analyticsData.cancelled_bookings
    );


    /* =========================================
       UPDATE STAT CARDS
    ========================================= */

    function updateStatistics() {

        setText("totalUsers", users.toLocaleString("en-IN"));

        setText("totalBookings", bookings.toLocaleString("en-IN"));

        setText("totalRevenue", formatMoney(revenue));

        setText("adminProfit", formatMoney(profit));

        setText("revenueMetric", formatMoney(revenue));

        setText("profitMetric", formatMoney(profit));

        setText("refundMetric", formatMoney(refunds));

        setText("donutTotal", bookings.toLocaleString("en-IN"));

    }


    /* =========================================
       BOOKING PERFORMANCE
    ========================================= */

    function updateBookingPerformance() {

        const confirmedPercentage =
            calculatePercentage(confirmed, bookings);

        const completedPercentage =
            calculatePercentage(completed, bookings);

        const cancelledPercentage =
            calculatePercentage(cancelled, bookings);


        setText(
            "confirmedCount",
            confirmed.toLocaleString("en-IN")
        );

        setText(
            "completedCount",
            completed.toLocaleString("en-IN")
        );

        setText(
            "cancelledCount",
            cancelled.toLocaleString("en-IN")
        );


        setText(
            "confirmedPercent",
            confirmedPercentage.toFixed(1) + "%"
        );

        setText(
            "completedPercent",
            completedPercentage.toFixed(1) + "%"
        );

        setText(
            "cancelledPercent",
            cancelledPercentage.toFixed(1) + "%"
        );


        setWidth("confirmedProgress", confirmedPercentage);

        setWidth("completedProgress", completedPercentage);

        setWidth("cancelledProgress", cancelledPercentage);


        /* DONUT CHART */

        const completedValue = Math.min(completed, bookings);

        const confirmedOnly = Math.max(
            0,
            Math.min(confirmed, bookings) - completedValue
        );

        const cancelledValue = Math.min(
            cancelled,
            Math.max(0, bookings - completedValue - confirmedOnly)
        );

        const otherValue = Math.max(
            0,
            bookings - completedValue - confirmedOnly - cancelledValue
        );


        let confirmedAngle = calculatePercentage(
            confirmedOnly,
            bookings
        );

        let completedAngle = calculatePercentage(
            completedValue,
            bookings
        );

        let cancelledAngle = calculatePercentage(
            cancelledValue,
            bookings
        );

        let otherAngle = calculatePercentage(
            otherValue,
            bookings
        );


        const donut = document.getElementById("bookingDonut");

        if (donut) {

            if (bookings === 0) {

                donut.style.background = "#e9eef5";

            } else {

                const first = confirmedAngle;

                const second = first + completedAngle;

                const third = second + cancelledAngle;

                donut.style.background = `
                    conic-gradient(
                        #2475d8 0% ${first}%,
                        #16a05d ${first}% ${second}%,
                        #e58a00 ${second}% ${third}%,
                        #aab5c5 ${third}% 100%
                    )
                `;

            }

        }

    }


    /* =========================================
       REVENUE PERFORMANCE
    ========================================= */

    function updateRevenuePerformance() {

        const maxAmount = Math.max(
            revenue,
            profit,
            refunds,
            1
        );

        const revenuePercentage =
            calculatePercentage(revenue, maxAmount);

        const profitPercentage =
            calculatePercentage(profit, maxAmount);

        const refundPercentage =
            calculatePercentage(refunds, maxAmount);


        setWidth("revenueProgress", revenuePercentage);

        setWidth("profitProgress", profitPercentage);

        setWidth("refundProgress", refundPercentage);

    }


    /* =========================================
       WEEKLY BOOKING BAR CHART
    ========================================= */

    function updateBookingChart() {

        const dailyBookings =
            Array.isArray(analyticsData.daily_bookings)
                ? analyticsData.daily_bookings
                : [];

        const values = [];

        for (let i = 0; i < 7; i++) {

            const item = dailyBookings[i] || {};

            values.push(
                getNumber(
                    item.booking_count,
                    item.total_bookings,
                    item.count
                )
            );

        }


        const maxValue = Math.max(...values, 1);


        for (let i = 0; i < 7; i++) {

            const barNumber = i + 1;

            const value = values[i];

            let percentage = (value / maxValue) * 100;

            if (value > 0) {
                percentage = Math.max(percentage, 5);
            }


            const bar = document.getElementById("bar" + barNumber);

            const barValue = document.getElementById(
                "barValue" + barNumber
            );

            if (bar) {
                bar.style.height = percentage + "%";
                bar.title = value + " bookings";
            }

            if (barValue) {
                barValue.textContent = value;
            }


            /* Update day labels if dates are available */

            const label = document.getElementById(
                "barLabel" + barNumber
            );

            if (label && item.booking_date) {

                const date = new Date(item.booking_date);

                if (!Number.isNaN(date.getTime())) {

                    label.textContent = date.toLocaleDateString(
                        "en-IN",
                        { weekday: "short" }
                    );

                }

            }

        }

    }


    /* =========================================
       ROUTE PERFORMANCE TABLE
    ========================================= */

    function updateRouteTable() {

        const tableBody = document.getElementById("routeTableBody");

        if (!tableBody) {
            return;
        }

        const routes = Array.isArray(analyticsData.popular_routes)
            ? analyticsData.popular_routes
            : [];

        tableBody.replaceChildren();


        if (routes.length === 0) {

            const row = document.createElement("tr");

            const cell = document.createElement("td");

            cell.colSpan = 4;
            cell.className = "empty-row";
            cell.textContent = "No route data available";

            row.appendChild(cell);
            tableBody.appendChild(row);

            return;

        }


        const maxBookings = Math.max(
            ...routes.map(route => getNumber(route.booking_count)),
            1
        );


        routes.forEach(function (route) {

            const routeName =
                route.route_name || "Unknown Route";

            const bookingCount = getNumber(
                route.booking_count,
                route.total_bookings
            );

            const routeRevenue = getNumber(
                route.route_revenue,
                route.revenue
            );


            let performance = "Low";
            let badgeClass = "badge-low";

            const percentage =
                (bookingCount / maxBookings) * 100;


            if (percentage >= 70) {

                performance = "High";
                badgeClass = "badge-high";

            } else if (percentage >= 35) {

                performance = "Medium";
                badgeClass = "badge-medium";

            }


            const row = document.createElement("tr");


            const routeCell = document.createElement("td");
            routeCell.className = "route";
            routeCell.textContent = routeName;


            const bookingCell = document.createElement("td");
            bookingCell.textContent =
                bookingCount.toLocaleString("en-IN");


            const revenueCell = document.createElement("td");
            revenueCell.className = "amount";
            revenueCell.textContent = formatMoney(routeRevenue);


            const performanceCell = document.createElement("td");

            const badge = document.createElement("span");
            badge.className = "badge " + badgeClass;
            badge.textContent = performance;

            performanceCell.appendChild(badge);


            row.appendChild(routeCell);
            row.appendChild(bookingCell);
            row.appendChild(revenueCell);
            row.appendChild(performanceCell);

            tableBody.appendChild(row);

        });

    }


    /* =========================================
       AUTOMATIC INSIGHTS
    ========================================= */

    function updateInsights() {

        let bookingMessage =
            "No bookings are available yet.";

        if (bookings > 0) {

            bookingMessage =
                `${confirmed} confirmed, ${completed} completed and ` +
                `${cancelled} cancelled bookings recorded.`;

        }


        let revenueMessage =
            "Revenue information is not available yet.";

        if (revenue > 0) {

            revenueMessage =
                `Gross revenue is ${formatMoney(revenue)} and ` +
                `platform profit is ${formatMoney(profit)}.`;

        }


        let routeMessage =
            "No popular route data is available yet.";

        const routes = Array.isArray(analyticsData.popular_routes)
            ? analyticsData.popular_routes
            : [];

        if (routes.length > 0) {

            const topRoute = routes[0];

            routeMessage =
                `${topRoute.route_name || "Top route"} is currently ` +
                `among the most popular routes with ` +
                `${getNumber(topRoute.booking_count)} bookings.`;

        }


        setText("bookingInsight", bookingMessage);

        setText("revenueInsight", revenueMessage);

        setText("routeInsight", routeMessage);

    }


    /* =========================================
       SIDEBAR MOBILE TOGGLE
    ========================================= */

    const sidebar = document.getElementById("sidebar");

    const overlay = document.getElementById("sidebarOverlay");

    const menuToggle = document.getElementById("menuToggle");


    function closeSidebar() {

        if (sidebar) {
            sidebar.classList.remove("open");
        }

        if (overlay) {
            overlay.classList.remove("show");
        }

    }


    if (menuToggle) {

        menuToggle.addEventListener("click", function () {

            if (sidebar) {
                sidebar.classList.toggle("open");
            }

            if (overlay) {
                overlay.classList.toggle("show");
            }

        });

    }


    if (overlay) {

        overlay.addEventListener("click", closeSidebar);

    }


    /* =========================================
       REFRESH BUTTON
    ========================================= */

    const refreshBtn = document.getElementById("refreshBtn");

    if (refreshBtn) {

        refreshBtn.addEventListener("click", function () {

            window.location.reload();

        });

    }


    /* =========================================
       PRINT BUTTON
    ========================================= */

    const printBtn = document.getElementById("printBtn");

    if (printBtn) {

        printBtn.addEventListener("click", function () {

            window.print();

        });

    }


    /* =========================================
       INITIALIZE DASHBOARD
    ========================================= */

    updateStatistics();

    updateBookingPerformance();

    updateRevenuePerformance();

    updateBookingChart();

    updateRouteTable();

    updateInsights();

});