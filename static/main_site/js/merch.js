(function () {
    var galleries = document.querySelectorAll("[data-merch-gallery]");

    if (!galleries.length) {
        return;
    }

    function revealThumb(gallery, activeThumb) {
        var strip = gallery.querySelector("[data-merch-gallery-strip]");
        if (!strip || !activeThumb) {
            return;
        }

        var maxScroll = Math.max(strip.scrollWidth - strip.clientWidth, 0);
        var centeredOffset = activeThumb.offsetLeft - ((strip.clientWidth - activeThumb.offsetWidth) / 2);
        var nextScroll = Math.max(0, Math.min(centeredOffset, maxScroll));

        try {
            strip.scrollTo({
                left: nextScroll,
                behavior: "smooth"
            });
        } catch (error) {
            strip.scrollLeft = nextScroll;
        }
    }

    function setActiveThumb(gallery, activeThumb) {
        var mainImage = gallery.querySelector("[data-merch-gallery-main]");
        var thumbs = gallery.querySelectorAll("[data-merch-gallery-thumb]");
        var fullSrc = activeThumb.getAttribute("data-full-src");
        var fullAlt = activeThumb.getAttribute("data-full-alt");

        if (!mainImage || !fullSrc) {
            return;
        }

        mainImage.setAttribute("src", fullSrc);
        if (fullAlt) {
            mainImage.setAttribute("alt", fullAlt);
        }

        thumbs.forEach(function (thumb) {
            var isActive = thumb === activeThumb;
            thumb.classList.toggle("is-active", isActive);
            thumb.setAttribute("aria-current", isActive ? "true" : "false");
        });

        revealThumb(gallery, activeThumb);
    }

    galleries.forEach(function (gallery) {
        var thumbs = gallery.querySelectorAll("[data-merch-gallery-thumb]");
        var scrollButtons = gallery.querySelectorAll("[data-merch-gallery-scroll]");

        thumbs.forEach(function (thumb) {
            thumb.addEventListener("click", function () {
                setActiveThumb(gallery, thumb);
            });
        });

        scrollButtons.forEach(function (button) {
            button.addEventListener("click", function () {
                var thumbList = Array.prototype.slice.call(thumbs);
                if (!thumbList.length) {
                    return;
                }

                var direction = Number(button.getAttribute("data-merch-gallery-scroll")) || 1;
                var activeIndex = thumbList.findIndex(function (thumb) {
                    return thumb.classList.contains("is-active");
                });
                if (activeIndex < 0) {
                    activeIndex = 0;
                }
                var nextIndex = (activeIndex + direction + thumbList.length) % thumbList.length;
                setActiveThumb(gallery, thumbList[nextIndex]);
            });
        });
    });
})();
