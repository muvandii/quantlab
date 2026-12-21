document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar toggle
  const menuBtn = document.getElementById("mobile-menu-btn");
  const sidebar = document.getElementById("sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", (e) => {
      if (
        sidebar.classList.contains("open") &&
        !sidebar.contains(e.target) &&
        !menuBtn.contains(e.target)
      ) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Dynamic trading rule rows (Add Strategy form)
  const addRuleBtn = document.getElementById("add-rule-row");
  const ruleContainer = document.getElementById("rules-container");
  if (addRuleBtn && ruleContainer) {
    addRuleBtn.addEventListener("click", () => {
      const row = document.createElement("div");
      row.className = "dynamic-row";
      row.innerHTML = `
        <select name="rule_type[]">
          <option value="ENTRY">ENTRY</option>
          <option value="EXIT">EXIT</option>
          <option value="RISK">RISK</option>
          <option value="FILTER">FILTER</option>
          <option value="POSITION_SIZING">POSITION_SIZING</option>
          <option value="OTHER">OTHER</option>
        </select>
        <input type="text" name="rule_title[]" placeholder="Short title (e.g. Long Entry)">
        <input type="text" name="rule_description[]" placeholder="Exact rule condition...">
        <button type="button" class="btn btn-danger btn-sm remove-row">Remove</button>
      `;
      ruleContainer.appendChild(row);
    });
  }

  // Dynamic experiment parameter rows
  const addParamBtn = document.getElementById("add-param-row");
  const paramContainer = document.getElementById("params-container");
  if (addParamBtn && paramContainer) {
    addParamBtn.addEventListener("click", () => {
      const row = document.createElement("div");
      row.className = "param-row";
      row.innerHTML = `
        <input type="text" name="param_name[]" placeholder="Parameter (e.g. lookback)">
        <input type="text" name="param_value[]" placeholder="Value (e.g. 20)">
        <input type="text" name="param_desc[]" placeholder="Optional note">
        <button type="button" class="btn btn-danger btn-sm remove-row">Remove</button>
      `;
      paramContainer.appendChild(row);
    });
  }

  // Event delegation for remove-row buttons
  document.addEventListener("click", (e) => {
    if (e.target.classList.contains("remove-row")) {
      const row = e.target.closest(".dynamic-row, .param-row");
      if (row) row.remove();
    }
  });
});
