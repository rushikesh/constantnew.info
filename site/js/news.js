// News page: draws the tabbed modules from feeds.json and fills each tab from data/<id>.json.
$(function () {
	var COOKIE = 'cni2'; // selected tab per module, as "module:feedId|..."
	var selected = readSelection();

	$(window).on('load resize', function () {
		$('html').niceScroll({cursoropacitymin: 0.4, zindex: -1});
	});
	$('body').tooltip({selector: '[rel=tooltip]', placement: 'right', html: true});

	$.getJSON('feeds.json').done(function (config) {
		$.each(config.news, drawModule);
		$('#col1, #col2').append('<div style="height:75px"></div>');
	}).fail(function () {
		$('#col1').text('Could not load the feed list. Please try again later.');
	});

	$('#allmodules').click(function () {
		var icon = $(this).find('i');
		var collapse = icon.hasClass('icon-th-list');
		$('.module-body')[collapse ? 'slideUp' : 'slideDown']('slow');
		icon.toggleClass('icon-th-list', !collapse).toggleClass('icon-th', collapse);
		return false;
	});

	function drawModule(index, module) {
		var tabs = $('<div class="tabs"></div>').css('top', Math.floor(index / 2) * 10 + 'px');
		var header = $('<a href="#" role="button" style="width:100%" class="ui-button ui-widget ui-state-default ui-corner-all ui-button-text-icon-secondary"><span class="ui-button-text"></span></a>');
		var body = $('<div class="module-body"><ul></ul></div>');
		var active = 0;

		header.find('span').text(module.title);
		header.click(function () {
			body.slideToggle('slow');
			return false;
		});
		$.each(module.feeds, function (i, feed) {
			var link = $('<a></a>').attr({href: '#' + feed.id, title: feed.title});
			link.append($('<div></div>').addClass('sprite ' + feed.icon));
			body.children('ul').append($('<li></li>').append(link));
			body.append($('<div></div>').attr('id', feed.id));
			if (selected[index] === feed.id) {
				active = i;
			}
		});
		tabs.append(header, body).appendTo(index % 2 ? '#col2' : '#col1');
		tabs.tabs({
			active: active,
			activate: function (event, ui) {
				var feed = module.feeds[ui.newTab.index()];
				selected[index] = feed.id;
				saveSelection();
				loadFeed(feed);
			}
		});
		tabs.css('width', '100%').find('.ui-tabs-nav').css('font-size', '.85em');
		loadFeed(module.feeds[active]);
	}

	function loadFeed(feed) {
		var panel = $('#' + feed.id);
		if (panel.data('loaded')) {
			return;
		}
		panel.html('<span style="position:relative;left:133px;top:48px;"><img src="img/ajax3.gif" alt="loading" /></span>');
		$.getJSON('data/' + feed.id + '.json').done(function (items) {
			var list = $('<ul></ul>');
			$.each(items, function (i, item) {
				list.append(drawItem(item));
			});
			var heading = $('<a target="_blank" rel="noopener"></a>').attr('href', feed.site).append($('<strong></strong>').text(feed.title));
			panel.empty().append($('<span style="display:block;height:16px;"></span>').append(heading), list);
			panel.data('loaded', true).niceScroll({zindex: -1});
		}).fail(function () {
			panel.text('Feed not received...');
		});
	}

	function drawItem(item) {
		var li = $('<li></li>').append(
			$('<a target="_blank" rel="tooltip"></a>').attr({href: item.link, title: tipHtml(item)}).text(item.title)
		);
		if (item.comments) {
			li.append($('<span class="pull-right"></span>').append(
				$('<a title="comments" target="_blank" rel="noopener"><i class="icon-comment"></i></a>').attr('href', item.comments)
			));
		}
		return li.append('<hr>');
	}

	// The tooltip is rendered as HTML, so everything in it is escaped.
	function tipHtml(item) {
		var html = escapeHtml(item.summary);
		if (item.image) {
			html += '<br><img alt="" src="' + escapeHtml(item.image) + '">';
		}
		return html;
	}

	function escapeHtml(text) {
		return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
	}

	function readSelection() {
		var found = {};
		var match = document.cookie.match(new RegExp('(?:^|; )' + COOKIE + '=([^;]*)'));
		$.each(match ? match[1].split('|') : [], function (i, pair) {
			var parts = pair.split(':');
			found[parts[0]] = parts[1];
		});
		return found;
	}

	function saveSelection() {
		var value = $.map(selected, function (id, index) { return index + ':' + id; }).join('|');
		document.cookie = COOKIE + '=' + value + '; max-age=' + 30 * 24 * 60 * 60 + '; path=/; SameSite=Lax';
	}
});
