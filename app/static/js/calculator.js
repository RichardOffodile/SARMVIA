  // ─── TAB SWITCHING ───────────────────────────────────────
  function switchTab(tab, btn) {
    document.querySelectorAll('.calc__tab-content').forEach(t => t.classList.remove('calc__tab-content--active'));
    document.querySelectorAll('.calc__tab').forEach(b => b.classList.remove('calc__tab--active'));
    document.getElementById('tab-' + tab).classList.add('calc__tab-content--active');
    btn.classList.add('calc__tab--active');
  }

  // ─── GP CALCULATOR ───────────────────────────────────────
  let rowCount = 0;

  function addCourseRow() {
    rowCount++;
    const row = document.createElement('div');
    row.className = 'calc__course-row';
    row.id = 'row-' + rowCount;
   row.innerHTML = `
  <input type="text" class="calc__course-input" placeholder="Course name" />
  <div class="calc__number-input">
    <button type="button" class="calc__number-btn" onclick="changeUnits(${rowCount}, -1)">−</button>
    <input type="number" class="calc__course-input unit-input" id="unit-${rowCount}"
           min="1" max="6" value="3" readonly>
    <button type="button" class="calc__number-btn" onclick="changeUnits(${rowCount}, 1)">+</button>
  </div>
  <input type="number" class="calc__course-input score-input" id="score-${rowCount}"
         min="0" max="100" step="0.5" placeholder="Score"
         oninput="updateGradeDisplay(${rowCount})"/>
  <div class="calc__grade-display" id="grade-${rowCount}">—</div>
  <div class="calc__grade-display" id="point-${rowCount}">—</div>
  <button class="calc__remove-btn" onclick="removeRow(${rowCount})">✕</button>
`;
    document.getElementById('course-rows').appendChild(row);
  }

  function changeUnits(id, delta) {
    const input = document.getElementById('unit-' + id);
    let val = parseInt(input.value) + delta;
    if (val < 1) val = 1;
    if (val > 6) val = 6;
    input.value = val;
    updateGradeDisplay(id);
  }

  function changeSemesters(delta) {
    const input = document.getElementById('remaining-semesters');
    let val = parseInt(input.value) + delta;
    if (val < 1) val = 1;
    if (val > 10) val = 10;
    input.value = val;
  }

  function removeRow(id) {
    const row = document.getElementById('row-' + id);
    if (row) row.remove();
  }

  function scoreToGrade(score) {
    if (score >= 70) return { grade: 'A', point: 5.0 };
    if (score >= 60) return { grade: 'B', point: 4.0 };
    if (score >= 50) return { grade: 'C', point: 3.0 };
    if (score >= 45) return { grade: 'D', point: 2.0 };
    if (score >= 40) return { grade: 'E', point: 1.0 };
    return { grade: 'F', point: 0.0 };
  }

  function cgpaToClass(cgpa) {
    if (cgpa >= 4.50) return 'First Class';
    if (cgpa >= 3.50) return 'Second Class Upper';
    if (cgpa >= 2.40) return 'Second Class Lower';
    if (cgpa >= 1.50) return 'Third Class';
    return 'Pass';
  }

  function updateGradeDisplay(id) {
    const score = parseFloat(document.getElementById('score-' + id).value);
    if (isNaN(score)) {
      document.getElementById('grade-' + id).textContent = '—';
      document.getElementById('point-' + id).textContent = '—';
      return;
    }
    const { grade, point } = scoreToGrade(score);
    document.getElementById('grade-' + id).textContent = grade;
    document.getElementById('point-' + id).textContent = point.toFixed(1);
  }

  function calculateGP() {
    const rows   = document.querySelectorAll('.calc__course-row');
    let totalUnits   = 0;
    let totalWeighted = 0;
    let valid = true;

    rows.forEach(row => {
      const unitInput  = row.querySelector('.unit-input');
      const scoreInput = row.querySelector('.score-input');
      const units = parseInt(unitInput.value);
      const score = parseFloat(scoreInput.value);

      if (isNaN(score)) { valid = false; return; }
      const { point } = scoreToGrade(score);
      totalUnits    += units;
      totalWeighted += units * point;
    });

    if (!valid || totalUnits === 0) {
      alert('Please fill in all scores before calculating.');
      return;
    }

    const gpa = totalWeighted / totalUnits;
    document.getElementById('total-units').textContent  = totalUnits;
    document.getElementById('total-points').textContent = totalWeighted.toFixed(2);
    document.getElementById('gpa-value').textContent    = gpa.toFixed(2);
    document.getElementById('gpa-class').textContent    = cgpaToClass(gpa);
    document.getElementById('gp-result').style.display  = 'flex';
  }

  // ─── TARGET CALCULATOR ───────────────────────────────────
function generateSemesterFields() {
    const count = parseInt(document.getElementById('remaining-semesters').value);
    const container = document.getElementById('semester-fields');
    container.innerHTML = '';

    for (let i = 1; i <= count; i++) {
      const field = document.createElement('div');
      field.className = 'calc__field';
      field.style.marginBottom = '15px';

      const label = document.createElement('label');
      label.className = 'calc__label';
      label.textContent = `Semester ${i} Credit Units`;

      const input = document.createElement('input');
      input.type = 'number';
      input.className = 'calc__input sem-credits';
      input.min = '1';
      input.max = '24';
      input.placeholder = 'e.g. 20';
      input.value = '20';
      input.style.webkitAppearance = 'none';
      input.style.MozAppearance = 'textfield';

      // Remove spinner arrows directly on the element
      input.addEventListener('focus', function() {
        this.style.webkitAppearance = 'none';
      });

      field.appendChild(label);
      field.appendChild(input);
      container.appendChild(field);
    }

    // Apply CSS to remove spinners after generation
    const style = document.createElement('style');
    style.textContent = `
      .sem-credits::-webkit-inner-spin-button,
      .sem-credits::-webkit-outer-spin-button {
        -webkit-appearance: none;
        margin: 0;
      }
      .sem-credits {
        -moz-appearance: textfield;
      }
    `;
    // Remove old injected style if exists
    const old = document.getElementById('sem-credits-style');
    if (old) old.remove();
    style.id = 'sem-credits-style';
    document.head.appendChild(style);
  }

  function calculateTarget() {
    const currentCgpa    = parseFloat(document.getElementById('current-cgpa').value);
    const totalCredits   = parseFloat(document.getElementById('total-credits').value);
    const targetCgpa     = parseFloat(document.getElementById('target-class').value);
    const targetClassName = document.getElementById('target-class').options[
      document.getElementById('target-class').selectedIndex].text;

    const semCreditsInputs = document.querySelectorAll('.sem-credits');
    if (semCreditsInputs.length === 0) {
      alert('Please generate semester fields first.');
      return;
    }

    let remainingCredits = 0;
    semCreditsInputs.forEach(input => {
      remainingCredits += parseFloat(input.value) || 0;
    });

    const totalFutureCredits = totalCredits + remainingCredits;

    // GP needed per remaining credit to hit target
    const currentWeighted  = currentCgpa * totalCredits;
    const neededWeighted   = targetCgpa * totalFutureCredits;
    const neededPoints     = neededWeighted - currentWeighted;
    const gpRequired       = neededPoints / remainingCredits;

    // Best possible CGPA (if student scores 5.0 in all remaining)
    const bestWeighted  = currentWeighted + (5.0 * remainingCredits);
    const bestCgpa      = bestWeighted / totalFutureCredits;
    const bestClass     = cgpaToClass(bestCgpa);

    // Display results
    document.getElementById('result-target-class').textContent = targetClassName;
    document.getElementById('result-best-cgpa').textContent    = bestCgpa.toFixed(2);
    document.getElementById('result-best-class').textContent   = bestClass;

    const msgEl = document.getElementById('result-message');

    if (gpRequired > 5.0) {
      document.getElementById('result-gp-required').textContent = gpRequired.toFixed(2) + ' (Impossible)';
      document.getElementById('result-gp-required').style.color = '#ff4444';
      msgEl.innerHTML = `
        <div class="calc__warning">
          Reaching ${targetClassName} is impossible with your current records.
          Even with a perfect 5.0 in all remaining semesters, the best you can
          achieve is ${bestClass} with a CGPA of ${bestCgpa.toFixed(2)}.
        </div>`;
    } else if (gpRequired <= 0) {
      document.getElementById('result-gp-required').textContent = 'Already achieved';
      document.getElementById('result-gp-required').style.color = '#4caf50';

      // Calculate GP needed to DROP to the class below
      const classes = [
        { name: 'First Class',          min: 4.50 },
        { name: 'Second Class Upper',   min: 3.50 },
        { name: 'Second Class Lower',   min: 2.40 },
        { name: 'Third Class',          min: 1.50 },
        { name: 'Pass',                 min: 0.00 }
      ];

      // Find current class
      const currentClass = classes.find(c => bestCgpa >= c.min) || classes[classes.length - 1];
      const currentClassIndex = classes.indexOf(currentClass);
      const classBelow = classes[currentClassIndex + 1];

      let dropMessage = '';
      if (classBelow) {
        // GP needed to drop below current class threshold
        const dropTargetCgpa  = currentClass.min - 0.01;
        const dropNeeded      = (dropTargetCgpa * totalFutureCredits - currentWeighted) / remainingCredits;
        const dropGP          = Math.max(0, dropNeeded).toFixed(2);

        dropMessage = `
          To fall below <strong>${currentClass.name}</strong> into 
          <strong>${classBelow.name}</strong>, your GP across remaining semesters 
          would need to drop below <strong>${dropGP}</strong>. 
          Stay above this and you're safe!`;
      } else {
        dropMessage = `You are in the highest possible class. Keep it up!`;
      }

      msgEl.innerHTML = `
        <div class="calc__success">
          You have already achieved <strong>${targetClassName}</strong> standing
          with a current CGPA of <strong>${currentCgpa}</strong>.
          <br><br>${dropMessage}
        </div>`;
    } else {
      document.getElementById('result-gp-required').textContent = gpRequired.toFixed(2);
      document.getElementById('result-gp-required').style.color = '#c9a84c';
      msgEl.innerHTML = `
        <div class="calc__success">
          You need a GP of ${gpRequired.toFixed(2)} per semester in your
          remaining ${semCreditsInputs.length} semester(s) to achieve ${targetClassName}.
        </div>`;
    }

    document.getElementById('target-result').style.display = 'block';
  }

  // Add 3 rows by default
  addCourseRow();
  addCourseRow();
  addCourseRow();
  generateSemesterFields();