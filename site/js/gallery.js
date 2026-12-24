// Image and Video pages: one row of thumbnails per feed. The page's data-page picks the list in feeds.json.
$(function () {
	var container = $('#cstmcontainer');

	$(window).on('load resize', refreshScroll);

	$.getJSON('feeds.json').done(function (config) {
		$.each(config[container.data('page')], drawFeed);
	}).fail(function () {
		container.text('Could not load the feed list. Please try again later.');
	});

	function refreshScroll() {
		$('html').niceScroll({cursoropacitymin: 0.4, zindex: -1});
	}

	function drawFeed(index, feed) {
		var title = $('<a target="_blank"></a>').attr('href', feed.site).text(feed.title);
		var row = $('<div class="row-fluid"></div>');
		container.append($('<div class="span12"></div>').append($('<div class="imgtitle"></div>').append(title), row));
		if (feed.id === 'image-pictureoftheday') {
			pictureSources(title);
		}
		$.getJSON('data/' + feed.id + '.json').done(function (items) {
			var list = $('<ul class="thumbnails"></ul>');
			$.each(items, function (i, item) {
				if (item.image) {
					list.append(drawThumbnail(item));
				}
			});
			row.append(list);
			refreshScroll();
		}).fail(function () {
			row.text('Feed not received...');
		});
	}

	function drawThumbnail(item) {
		var image = $('<img>').attr({alt: item.title}).one('error', function () {
			this.src = 'img/404kitten.jpg';
		}).attr('src', item.image);
		return $('<li></li>').append(
			$('<a class="thumbnail" target="_blank" rel="noopener"></a>').attr({href: item.link, title: item.title}).append(image)
		);
	}

	function pictureSources(title) {
		var sources = [
			['apod', 'https://apod.nasa.gov/apod/'],
			['NationalGeographic', 'https://www.nationalgeographic.com/photo-of-the-day'],
			['Wikimedia', 'https://commons.wikimedia.org/wiki/Commons:Picture_of_the_day'],
			['Wikipedia', 'https://en.wikipedia.org/wiki/Wikipedia:Picture_of_the_day']
		];
		var links = $.map(sources, function (s) {
			return '<a href="' + s[1] + '" target="_blank">' + s[0] + '</a>';
		}).join('<br>');
		title.removeAttr('target').attr('href', '#').popover({title: 'Sources', content: links, placement: 'right', html: true, trigger: 'click'});
		title.click(function () {
			return false; // the popover opens itself; don't follow the link
		});
	}
});
