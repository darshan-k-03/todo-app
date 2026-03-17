function loadCharts(done, pending, total) {
    new Chart(document.getElementById("donutChart"), {
        type: "doughnut",
        data: {
            labels: ["Done", "Pending"],
            datasets: [{
                data: [done, pending],
                backgroundColor: ["#28a745", "#ffc107"],
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: "bottom" } }
        }
    });

    new Chart(document.getElementById("barChart"), {
        type: "bar",
        data: {
            labels: ["Total", "Done", "Pending"],
            datasets: [{
                data: [total, done, pending],
                backgroundColor: ["#007bff", "#28a745", "#ffc107"],
                borderRadius: 6
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, ticks: { stepSize: 1 } }
            }
        }
    });
}