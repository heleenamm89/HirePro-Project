function toggleWorkerFields(role) {
    const workerFields = document.getElementById("workerFields"); 
    const inputs = workerFields.querySelectorAll("input, select, textarea");

    if (role === "worker") {
        workerFields.style.display = "block";
        inputs.forEach(el => {el.disabled = false; el => el.required = true;});
    } else {
        workerFields.style.display = "none";
        inputs.forEach(el => {el.required = false; el => el.required = false;});
    }
}

window.onload = function () {
    const role = document.getElementById("role").value;
    toggleWorkerFields(role);
};

document.getElementById("state").addEventListener("change", function () {
    var stateid = this.value;

    fetch("/get-cities/?state_id=" + stateid)
    .then(response => response.json())
    .then(data => {
        var cityDropdown = document.getElementById("city");
        cityDropdown.innerHTML = '<option value="">Select City</option>';

        data.cities.forEach(function(city) {
            cityDropdown.innerHTML += `<option value="${city.id}">${city.city}</option>`;
        });
    });
});