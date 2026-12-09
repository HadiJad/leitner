/* ==========================================================================
   TableTools — Excel-like per-column filtering and sorting, 100% offline.
   Applied to every <table data-tabletools>. Features:
     - A filter input row under the table header (one input per column).
     - Click a column header to sort ascending, click again for descending.
     - "Clear filters & sorting" button restores the original row order.
   No external dependency, no network access — works on an air-gapped LAN.
   ========================================================================== */
(function () {
    'use strict';
    var T = window.TT_I18N || {};
    document.querySelectorAll('table[data-tabletools]').forEach(init);

    function init(table) {
        var tbody = table.tBodies[0];
        var headerRow = table.tHead ? table.tHead.rows[0] : null;
        if (!tbody || !headerRow) return;

        var dataRows = Array.prototype.filter.call(tbody.rows, function (r) {
            return !r.hasAttribute('data-tt-empty') && !r.hasAttribute('data-tt-nomatch');
        });
        if (!dataRows.length) return; // nothing to filter/sort

        var cols = headerRow.cells.length;

        // Hide the Django {% empty %} row while tools are active.
        var emptyRow = tbody.querySelector('tr[data-tt-empty]');
        if (emptyRow) emptyRow.hidden = true;

        // "No rows match" row (kept at the end of the tbody).
        var noMatch = document.createElement('tr');
        noMatch.setAttribute('data-tt-nomatch', '');
        noMatch.hidden = true;
        var nmCell = document.createElement('td');
        nmCell.colSpan = cols;
        nmCell.className = 'tt-nomatch';
        nmCell.textContent = T.noMatch || '—';
        noMatch.appendChild(nmCell);
        tbody.appendChild(noMatch);

        // Toolbar with the clear button, above the table wrapper.
        var wrap = table.closest('.table-wrap') || table.parentNode;
        var toolbar = document.createElement('div');
        toolbar.className = 'tt-toolbar';
        var clearBtn = document.createElement('button');
        clearBtn.type = 'button';
        clearBtn.className = 'tt-clear-btn';
        clearBtn.textContent = '✖ ' + (T.clear || '');
        clearBtn.disabled = true;
        clearBtn.addEventListener('click', reset);
        toolbar.appendChild(clearBtn);
        wrap.parentNode.insertBefore(toolbar, wrap);

        // Filter input row + sortable headers.
        var filterRow = document.createElement('tr');
        filterRow.className = 'tt-filter-row';
        var inputs = [];
        var state = { col: -1, dir: 1 };

        Array.prototype.forEach.call(headerRow.cells, function (th, idx) {
            if (th.hasAttribute('data-tt-skip')) {
                inputs.push(null);
                filterRow.appendChild(document.createElement('td'));
                return;
            }
            th.classList.add('tt-sortable');
            th.title = T.sortHint || '';
            var ind = document.createElement('span');
            ind.className = 'tt-sort-ind';
            ind.setAttribute('aria-hidden', 'true');
            th.appendChild(ind);

            var td = document.createElement('td');
            var inp = document.createElement('input');
            inp.type = 'text';
            inp.className = 'tt-filter-input';
            inp.placeholder = T.filter || '';
            inp.setAttribute('aria-label', (th.textContent || '').trim());
            // Prevent the parent <th> sort handler from firing when clicking
            // inside the input, and stop Enter from submitting page forms.
            inp.addEventListener('click', function (e) { e.stopPropagation(); });
            inp.addEventListener('keydown', function (e) {
                if (e.key === 'Enter') e.preventDefault();
            });
            inp.addEventListener('input', apply);
            td.appendChild(inp);
            filterRow.appendChild(td);
            inputs.push(inp);

            th.addEventListener('click', function () {
                if (state.col === idx) {
                    state.dir = -state.dir;
                } else {
                    state.col = idx;
                    state.dir = 1;
                }
                apply();
            });
        });
        table.tHead.appendChild(filterRow);

        function cellValue(row, idx) {
            var cell = row.cells[idx];
            if (!cell) return '';
            if (cell.hasAttribute('data-tt-value')) return cell.getAttribute('data-tt-value');
            return (cell.textContent || '').trim();
        }

        function apply() {
            var filters = inputs.map(function (inp) {
                return inp ? inp.value.trim().toLowerCase() : '';
            });
            var anyFilter = filters.some(function (f) { return f !== ''; });

            var visible = [];
            dataRows.forEach(function (row) {
                var show = true;
                for (var i = 0; i < filters.length; i++) {
                    if (!filters[i]) continue;
                    if (cellValue(row, i).toLowerCase().indexOf(filters[i]) === -1) {
                        show = false;
                        break;
                    }
                }
                row.hidden = !show;
                if (show) visible.push(row);
            });

            if (state.col >= 0) {
                var col = state.col, dir = state.dir;
                visible.sort(function (a, b) {
                    var va = cellValue(a, col), vb = cellValue(b, col);
                    var na = parseFloat(va), nb = parseFloat(vb);
                    if (va !== '' && vb !== '' && !isNaN(na) && !isNaN(nb)) {
                        return (na - nb) * dir;
                    }
                    return va.localeCompare(vb, window.LANG === 'fa' ? 'fa' : 'en') * dir;
                });
            }

            visible.forEach(function (row) { tbody.appendChild(row); });
            tbody.appendChild(noMatch); // keep the no-match row last

            Array.prototype.forEach.call(headerRow.cells, function (th, idx) {
                var indEl = th.querySelector('.tt-sort-ind');
                if (!indEl) return;
                if (idx === state.col) {
                    indEl.textContent = state.dir === 1 ? '▲' : '▼';
                    th.classList.add('tt-sorted');
                    th.classList.toggle('tt-desc', state.dir === -1);
                } else {
                    indEl.textContent = '';
                    th.classList.remove('tt-sorted', 'tt-desc');
                }
            });

            noMatch.hidden = visible.length !== 0;
            clearBtn.disabled = !anyFilter && state.col < 0;
        }

        function reset() {
            inputs.forEach(function (inp) { if (inp) inp.value = ''; });
            state.col = -1;
            state.dir = 1;
            apply();
        }

        apply();
    }
})();
